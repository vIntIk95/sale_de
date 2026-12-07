#!/usr/bin/env python3
"""Build a Cyberport catalogue containing only verified discounts of 50% or more.

Cyberport progressively loads outlet products behind a "Mehr Produkte anzeigen"
button. Playwright expands those lists before product URLs are checked. Prices
are then read from each Cyberport product detail page; no prices are guessed.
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
MAX_PRODUCTS_TO_CHECK = 7500
MAX_LOAD_MORE_CLICKS = 360
OUTPUT = Path("cyberport/cyberport-products.json")
SOURCES = [
    f"{ROOT}/angebote/cyberdeals.html",
    f"{ROOT}/angebote/aktionen/notebook-aktion.html",
    f"{ROOT}/angebote/aktionen/pc-aktion.html",
    f"{ROOT}/angebote/aktionen/smartphone-sale.html",
    f"{ROOT}/angebote/aktionen.html",
    f"{ROOT}/markenshops/outlet/restposten-a-ware-.html",
    f"{ROOT}/markenshops/outlet/gebrauchtware-b-ware-.html",
    f"{ROOT}/markenshops/outlet/warehouse-deals.html",
    f"{ROOT}/angebote.html",
    # Keep the known CyberDeal in the scan even if its campaign page changes.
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

    # Cyberport displays e.g. "-51% 509,99 € UVP 249,99 €".
    # Both prices are mandatory; current price must be below the UVP.
    discount_match = re.search(r"[−–-]\s*(\d{1,3}(?:[.,]\d)?)\s*%", main_text)
    search_text = (
        main_text[discount_match.end():discount_match.end() + 500]
        if discount_match else main_text[:850]
    )
    prices = parse_money_values(search_text)
    if len(prices) < 2:
        return None

    old_price, current_price = prices[0], prices[1]
    if old_price <= 0 or current_price <= 0 or current_price >= old_price:
        return None

    calculated_discount = (old_price - current_price) / old_price * 100
    if calculated_discount + 0.01 < MIN_DISCOUNT:
        return None

    # If Cyberport prints a percentage badge, reject any conflict with the price
    # calculation. Rounding differences of up to one percentage point are fine.
    if discount_match:
        displayed_discount = float(discount_match.group(1).replace(",", "."))
        if displayed_discount + 1.0 < MIN_DISCOUNT:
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
    else:
        availability = "Наличие уточняйте на сайте"

    return {
        "title": title,
        "url": url,
        "image": image_url,
        "old_price": round(old_price, 2),
        "current_price": round(current_price, 2),
        "discount": round(calculated_discount, 1),
        "availability": availability,
    }


def collect_source_links(source: str, browser=None) -> list[str]:
    """Collect all product detail links from a source page, loading more as needed."""
    if browser is not None:
        page = browser.new_page()
        page.set_default_timeout(12000)
        try:
            page.goto(source, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(900)
            unchanged_rounds = 0

            for _ in range(MAX_LOAD_MORE_CLICKS):
                before = page.locator('a[href*="/pdp/"]').count()
                buttons = page.locator("button").filter(
                    has_text=re.compile(r"Mehr Produkte anzeigen|Mehr laden", re.I)
                )
                if buttons.count() == 0:
                    break

                button = buttons.last
                if not button.is_visible() or button.is_disabled():
                    break

                try:
                    button.click(timeout=10000)
                    page.wait_for_function(
                        "(oldCount) => document.querySelectorAll('a[href*=\"/pdp/\"]').length > oldCount",
                        arg=before,
                        timeout=12000,
                    )
                    unchanged_rounds = 0
                except Exception:
                    page.wait_for_timeout(1200)
                    after = page.locator('a[href*="/pdp/"]').count()
                    if after <= before:
                        unchanged_rounds += 1
                        if unchanged_rounds >= 2:
                            break

            return page.locator('a[href*="/pdp/"]').evaluate_all(
                "elements => elements.map(element => element.href)"
            )
        finally:
            page.close()

    html = fetch(source)
    return [urljoin(source, href) for href in parse_page(html).links]


def main() -> int:
    collected_at = datetime.now(timezone.utc).isoformat()
    source_errors: list[str] = []
    product_urls: list[str] = []
    seen_urls: set[str] = set()
    successful_sources = 0

    try:
        from playwright.sync_api import sync_playwright
        playwright_context = sync_playwright()
    except Exception as exc:
        playwright_context = None
        source_errors.append(f"Playwright недоступен, использую только статический HTML: {exc}")

    if playwright_context is not None:
        with playwright_context as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                for source in SOURCES:
                    try:
                        links = collect_source_links(source, browser)
                        successful_sources += 1
                        for link in links:
                            product_url = clean_url(link, source)
                            if product_url and product_url not in seen_urls:
                                seen_urls.add(product_url)
                                product_urls.append(product_url)
                        print(f"Страница {source}: карточек {len(links)}")
                    except Exception as exc:
                        source_errors.append(f"{source}: {exc}")
            finally:
                browser.close()
    else:
        for source in SOURCES:
            try:
                links = collect_source_links(source)
                successful_sources += 1
                for link in links:
                    product_url = clean_url(link, source)
                    if product_url and product_url not in seen_urls:
                        seen_urls.add(product_url)
                        product_urls.append(product_url)
            except Exception as exc:
                source_errors.append(f"{source}: {exc}")

    if successful_sources == 0:
        raise RuntimeError("Все страницы Cyberport недоступны; прежний каталог сохранён.")
    if not product_urls:
        raise RuntimeError("На страницах Cyberport не найдено ни одной карточки товара; прежний каталог сохранён.")

    candidates = product_urls[:MAX_PRODUCTS_TO_CHECK]
    products: list[dict] = []
    product_errors: list[str] = []
    checked = 0
    print(f"Всего ссылок на товары: {len(product_urls)}. Проверяю {len(candidates)} карточек.")

    # Keep the request rate moderate while scanning thousands of Outlet listings.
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
                print(f"Проверено {index}/{len(candidates)} карточек; найдено скидок 50%+: {len(products)}")

    if checked == 0:
        raise RuntimeError("Не удалось проверить ни одной карточки товара; прежний каталог сохранён.")
    if checked < len(candidates) * 0.5:
        raise RuntimeError(
            f"Проверено только {checked} из {len(candidates)} карточек. "
            "Вероятна блокировка/ошибка источника; прежний каталог сохранён."
        )

    products.sort(key=lambda product: (-product["discount"], product["current_price"], product["title"]))
    result = {
        "store": "CYBERPORT",
        "minimum_discount": MIN_DISCOUNT,
        "collected_at": collected_at,
        "source_pages": SOURCES,
        "products_discovered": len(product_urls),
        "products_checked": checked,
        "products_found": len(products),
        "truncated": len(product_urls) > MAX_PRODUCTS_TO_CHECK,
        "products": products,
        "warnings": source_errors + product_errors[:30],
        "note": (
            "Показаны только товары, у которых на странице Cyberport подтверждены "
            "старая цена, текущая цена и скидка не менее 50%. "
            "Полнота зависит от доступности публичных страниц и ограничений магазина."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"CYBERPORT: найдено ссылок {len(product_urls)}, проверено {checked}, "
        f"скидок от 50%: {len(products)}."
    )
    if result["warnings"]:
        print(f"Предупреждений: {len(result['warnings'])}")
    if result["truncated"]:
        print(f"Внимание: достигнут лимит {MAX_PRODUCTS_TO_CHECK}; часть карточек не проверена.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ОШИБКА: {error}", file=sys.stderr)
        raise SystemExit(1)
