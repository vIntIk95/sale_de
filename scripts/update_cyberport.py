#!/usr/bin/env python3
"""Collect Cyberport products with a verified discount of 50% or more.

Sources are Cyberport's current deals, campaign pages and outlet listings.
The collector expands progressive product lists, checks every discovered product
page, and requires Cyberport's own discount badge plus matching UVP/current prices.
"""
from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

ROOT = "https://www.cyberport.de"
MIN_DISCOUNT = 50.0
MAX_PRODUCTS_TO_CHECK = 5000
MAX_LOAD_MORE_CLICKS = 120
MAX_PROMOTION_PAGES = 100
OUTPUT = Path("cyberport/cyberport-products.json")
SOURCES = [
    f"{ROOT}/angebote.html",
    f"{ROOT}/angebote/cyberdeals.html",
    f"{ROOT}/angebote/aktionen.html",
    f"{ROOT}/angebote/aktionen/notebook-aktion.html",
    f"{ROOT}/angebote/aktionen/pc-aktion.html",
    f"{ROOT}/angebote/aktionen/smartphone-sale.html",
    f"{ROOT}/markenshops/outlet/restposten-a-ware-.html",
    f"{ROOT}/markenshops/outlet/warehouse-deals.html",
    # Known CyberDeal, checked live like every other product.
    f"{ROOT}/haushalt/kaffee-espresso/kaffeevollautomaten/krups/pdp/k007-10j/krups-ea-8161-espresso-kaffee-vollautomat-weiss.html",
]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.7",
}


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.meta: dict[str, str] = {}
        self.text_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.in_h1 = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "a" and values.get("href"):
            self.links.append(values["href"])
        if tag.lower() == "meta":
            key = values.get("property") or values.get("name") or values.get("itemprop")
            content = values.get("content")
            if key and content:
                self.meta[key.lower()] = content
        if tag.lower() == "h1":
            self.in_h1 += 1
        if tag.lower() == "img":
            alt = values.get("alt", "").strip()
            if alt and not self.meta.get("first_image_alt"):
                self.meta["first_image_alt"] = alt
            src = values.get("src") or values.get("data-src") or values.get("data-original")
            if src and not self.meta.get("first_image"):
                self.meta["first_image"] = src

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "h1" and self.in_h1:
            self.in_h1 -= 1

    def handle_data(self, data: str) -> None:
        chunk = data.strip()
        if chunk:
            self.text_parts.append(chunk)
            if self.in_h1:
                self.h1_parts.append(chunk)


def fetch(url: str, attempts: int = 3) -> str:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            request = Request(url, headers=HEADERS)
            with urlopen(request, timeout=35) as response:
                if response.status >= 400:
                    raise RuntimeError(f"HTTP {response.status}")
                return response.read().decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError, RuntimeError) as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Не удалось загрузить {url}: {last_error}")


def parse_page(html: str) -> PageParser:
    parser = PageParser()
    parser.feed(html)
    return parser


def clean_url(raw_url: str, base: str) -> str | None:
    absolute = urljoin(base, raw_url.strip())
    parts = urlsplit(absolute)
    if parts.scheme not in ("http", "https") or parts.hostname not in (
        "www.cyberport.de", "cyberport.de"
    ):
        return None
    if "/pdp/" not in parts.path.lower():
        return None
    return urlunsplit(("https", "www.cyberport.de", parts.path, "", ""))


def money_to_float(value: str) -> float | None:
    try:
        return float(value.replace(".", "").replace(",", "."))
    except ValueError:
        return None


def parse_money_values(text: str) -> list[float]:
    pattern = re.compile(r"(?<!\d)(\d{1,3}(?:\.\d{3})*,\d{2})\s*(?:€|EUR)")
    values: list[float] = []
    for match in pattern.finditer(text):
        value = money_to_float(match.group(1))
        if value is not None:
            values.append(value)
    return values


def read_product(url: str) -> dict | None:
    html = fetch(url)
    parser = parse_page(html)
    text = re.sub(r"\s+", " ", " ".join(parser.text_parts)).replace("\xa0", " ")
    title = (
        parser.meta.get("og:title")
        or parser.meta.get("twitter:title")
        or " ".join(parser.h1_parts)
        or parser.meta.get("first_image_alt")
        or ""
    ).strip()
    if not title:
        return None

    heading = " ".join(parser.h1_parts).strip()
    heading_pos = text.find(heading) if heading else -1
    main_text = text[max(heading_pos, 0):] if heading_pos >= 0 else text

    # Cyberport product pages show the official badge followed by UVP and deal price:
    # "-51% 509,99 € UVP 249,99 €". A generic "Sale" label is not sufficient.
    discount_match = re.search(r"[−–-]\s*(\d{1,3}(?:[.,]\d)?)\s*%", main_text)
    if not discount_match:
        return None

    displayed_discount = float(discount_match.group(1).replace(",", "."))
    if displayed_discount + 0.001 < MIN_DISCOUNT:
        return None

    prices = parse_money_values(main_text[discount_match.end():discount_match.end() + 500])
    if len(prices) < 2:
        return None

    old_price, current_price = prices[0], prices[1]
    if old_price <= 0 or current_price <= 0 or current_price >= old_price:
        return None

    calculated_discount = (old_price - current_price) / old_price * 100
    # The shop rounds the displayed percentage to whole points; allow normal rounding,
    # but reject unrelated prices accidentally picked up from the page.
    if calculated_discount < MIN_DISCOUNT - 1.0:
        return None
    if abs(calculated_discount - displayed_discount) > 2.0:
        return None

    image_url = parser.meta.get("og:image") or parser.meta.get("first_image")
    if image_url:
        image_url = urljoin(url, image_url)

    lower_text = text.lower()
    if "sofort verfügbar" in lower_text:
        availability = "Сразу доступен"
    elif "ausverkauft" in lower_text:
        availability = "Распродан"
    elif "nicht verfügbar" in lower_text:
        availability = "Нет в наличии"
    elif "verfügbar ab" in lower_text:
        availability = "Скоро в наличии"
    else:
        availability = "Наличие уточняйте на сайте"

    return {
        "title": title,
        "url": url,
        "image": image_url,
        "old_price": round(old_price, 2),
        "current_price": round(current_price, 2),
        "discount": round(displayed_discount, 1),
        "calculated_discount": round(calculated_discount, 2),
        "availability": availability,
    }


def expand_and_collect(page, source: str) -> tuple[list[str], list[str]]:
    """Load every progressive batch exposed by a Cyberport page."""
    page.set_default_timeout(12000)
    response = page.goto(source, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(800)
    if response is not None and response.status >= 400:
        try:
            page_title = page.title()
            body_preview = page.locator("body").inner_text(timeout=2500)[:240]
        except Exception:
            page_title, body_preview = "", ""
        raise RuntimeError(
            f"HTTP {response.status}; title={page_title!r}; body={body_preview!r}"
        )
    unchanged_rounds = 0

    for _ in range(MAX_LOAD_MORE_CLICKS):
        before = page.locator('a[href*="/pdp/"]').count()
        load_more = page.get_by_text(
            re.compile(r"Mehr Produkte anzeigen|Mehr laden|Weitere Produkte laden", re.I)
        ).last

        try:
            if load_more.count() and load_more.is_visible():
                load_more.click(timeout=10000)
                page.wait_for_timeout(700)
            else:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(900)
        except Exception:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(900)

        after = page.locator('a[href*="/pdp/"]').count()
        if after <= before:
            unchanged_rounds += 1
            if unchanged_rounds >= 3:
                break
        else:
            unchanged_rounds = 0

    product_links = page.locator('a[href*="/pdp/"]').evaluate_all(
        "elements => elements.map(element => element.href)"
    )
    promo_links = page.locator('a[href*="/angebote/"]').evaluate_all(
        "elements => elements.map(element => element.href)"
    )
    return product_links, promo_links


def preserve_previous_catalogue(message: str, warnings: list[str]) -> int:
    """Keep the last usable products when Cyberport blocks automated collection."""
    if OUTPUT.exists():
        try:
            result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            result = {"store": "CYBERPORT", "minimum_discount": MIN_DISCOUNT, "products": []}
    else:
        result = {"store": "CYBERPORT", "minimum_discount": MIN_DISCOUNT, "products": []}

    result["last_scan_at"] = datetime.now(timezone.utc).isoformat()
    result["collection_status"] = "blocked"
    result["collection_message"] = message
    result["products_checked"] = 0
    result["warnings"] = (warnings or [])[:40]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
    print("Сбор Cyberport заблокирован; сохранён предыдущий список товаров.")
    print(message)
    for warning in result["warnings"][:10]:
        print(f"Предупреждение: {warning}")
    return 0


def main() -> int:
    collected_at = datetime.now(timezone.utc).isoformat()
    source_errors: list[str] = []
    product_urls: list[str] = []
    seen_urls: set[str] = set()
    successful_sources = 0
    promotion_pages: list[str] = []

    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        raise RuntimeError(
            "Playwright не установлен. Проверьте шаг установки браузера в GitHub Actions."
        ) from exc

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            for source in SOURCES:
                try:
                    product_links, promo_links = expand_and_collect(page, source)
                    successful_sources += 1
                    for link in product_links:
                        product_url = clean_url(link, source)
                        if product_url and product_url not in seen_urls:
                            seen_urls.add(product_url)
                            product_urls.append(product_url)

                    if source.rstrip("/") in (
                        f"{ROOT}/angebote.html",
                        f"{ROOT}/angebote/aktionen.html",
                    ):
                        for link in promo_links:
                            absolute = urljoin(source, link)
                            parts = urlsplit(absolute)
                            if (
                                parts.hostname in ("www.cyberport.de", "cyberport.de")
                                and parts.path.startswith("/angebote/")
                                and parts.path != "/angebote.html"
                            ):
                                promotion_pages.append(urlunsplit(("https", "www.cyberport.de", parts.path, "", "")))

                    print(f"Cyberport-Seite {source}: {len(product_links)} Produktlinks")
                except Exception as exc:
                    source_errors.append(f"{source}: {exc}")
                time.sleep(0.4)

            # Follow promotion/campaign links found on Cyberport's own offers pages.
            for promo_url in list(dict.fromkeys(promotion_pages))[:MAX_PROMOTION_PAGES]:
                if promo_url in SOURCES:
                    continue
                try:
                    product_links, _ = expand_and_collect(page, promo_url)
                    successful_sources += 1
                    for link in product_links:
                        product_url = clean_url(link, promo_url)
                        if product_url and product_url not in seen_urls:
                            seen_urls.add(product_url)
                            product_urls.append(product_url)
                except Exception as exc:
                    source_errors.append(f"{promo_url}: {exc}")
                time.sleep(0.25)
        finally:
            browser.close()

    if successful_sources == 0 or not product_urls:
        return preserve_previous_catalogue(
            "Cyberport не отдал карточки товаров. Возможна блокировка автоматических запросов (HTTP 403) или изменение структуры страниц.",
            source_errors,
        )

    candidates = product_urls[:MAX_PRODUCTS_TO_CHECK]
    products: list[dict] = []
    product_errors: list[str] = []
    checked = 0
    print(
        f"Найдено ссылок: {len(product_urls)}. "
        f"Проверяю {len(candidates)} карточек товаров."
    )

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(read_product, url): url for url in candidates}
        for index, future in enumerate(as_completed(futures), start=1):
            try:
                item = future.result()
                checked += 1
                if item:
                    products.append(item)
            except Exception as exc:
                product_errors.append(f"{futures[future]}: {exc}")
            if index % 100 == 0:
                print(
                    f"Проверено {index}/{len(candidates)}; "
                    f"найдено скидок 50%+: {len(products)}"
                )

    if checked == 0 or checked < len(candidates) * 0.5:
        return preserve_previous_catalogue(
            f"Проверено только {checked} из {len(candidates)} карточек. "
            "Вероятна блокировка/ошибка источника; предыдущий список сохранён.",
            source_errors + product_errors[:30],
        )

    products.sort(
        key=lambda product: (
            -product["discount"],
            product["current_price"],
            product["title"],
        )
    )
    result = {
        "store": "CYBERPORT",
        "minimum_discount": MIN_DISCOUNT,
        "collected_at": collected_at,
        "dataset_updated_at": collected_at,
        "last_scan_at": collected_at,
        "collection_status": "ok",
        "collection_message": "Каталог успешно обновлён по карточкам CYBERPORT.",
        "source_pages": SOURCES,
        "promotion_pages_discovered": len(set(promotion_pages)),
        "products_discovered": len(product_urls),
        "products_checked": checked,
        "products_found": len(products),
        "truncated": len(product_urls) > MAX_PRODUCTS_TO_CHECK,
        "products": products,
        "warnings": source_errors + product_errors[:30],
        "note": (
            "Показаны товары из публичных разделов Cyberport с актуальными акциями, "
            "у которых на товарной странице есть официальный значок скидки не менее "
            "50%, старая цена UVP и текущая цена. Каталог обновляется автоматически. "
            "Cyberport может ограничивать автоматические запросы или менять структуру страниц."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"CYBERPORT: обнаружено ссылок {len(product_urls)}, проверено {checked}, "
        f"скидок от 50%: {len(products)}."
    )
    if result["warnings"]:
        print(f"Предупреждений: {len(result['warnings'])}")
    if result["truncated"]:
        print(
            f"Внимание: достигнут лимит {MAX_PRODUCTS_TO_CHECK}; "
            "часть карточек не проверена."
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ОШИБКА: {error}", file=sys.stderr)
        raise SystemExit(1)
