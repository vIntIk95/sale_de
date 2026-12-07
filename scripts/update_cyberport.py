#!/usr/bin/env python3
"""Collect Cyberport products with a verified discount of at least 50%.

The collector follows product links published on Cyberport's own offers, sale and
outlet pages. Prices are read from each product page; no guessed prices are used.
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

ROOT = "https://www.cyberport.de"
MIN_DISCOUNT = 50.0
MAX_PRODUCTS_TO_CHECK = 180
OUTPUT = Path("cyberport/cyberport-products.json")
SOURCES = [
    f"{ROOT}/angebote.html",
    f"{ROOT}/angebote/aktionen.html",
    f"{ROOT}/angebote/cyberdeals.html",
    f"{ROOT}/angebote/aktionen/notebook-aktion.html",
    f"{ROOT}/angebote/aktionen/pc-aktion.html",
    f"{ROOT}/markenshops/outlet/restposten-a-ware-.html",
    f"{ROOT}/markenshops/outlet/gebrauchtware-b-ware-.html",
    f"{ROOT}/markenshops/outlet/warehouse-deals.html",
    # Existing verified candidate: re-check its current price on every run.
    f"{ROOT}/marken/krups/pdp/K007-10J/Krups-EA-8161-Kaffeevollautomat-Wei-.html",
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
        values = {k.lower(): (v or "") for k, v in attrs}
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
    # Remove tracking query parameters so the same product is checked once.
    return urlunsplit(("https", "www.cyberport.de", parts.path, "", ""))


def money_to_float(value: str) -> float | None:
    normalized = value.replace(".", "").replace(",", ".")
    try:
        return float(normalized)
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

    # Product detail pages show the discount, UVP and current VAT-inclusive price
    # together near the beginning of the main product block.
    title_pos = text.find(" ".join(parser.h1_parts).strip()) if parser.h1_parts else -1
    main_text = text[max(title_pos, 0):] if title_pos >= 0 else text
    discount_match = re.search(r"[−–-]\s*(\d{1,2}(?:[.,]\d)?)\s*%", main_text)
    search_text = main_text[discount_match.end():discount_match.end() + 420] if discount_match else main_text[:700]
    prices = parse_money_values(search_text)

    # In Cyberport's product price block the UVP is shown first, followed by
    # the current price. Require both values and validate the direction.
    if len(prices) < 2:
        return None
    old_price, current_price = prices[0], prices[1]
    if old_price <= 0 or current_price <= 0 or current_price >= old_price:
        return None

    calculated_discount = (old_price - current_price) / old_price * 100
    if calculated_discount + 0.01 < MIN_DISCOUNT:
        return None
    if discount_match:
        displayed_discount = float(discount_match.group(1).replace(",", "."))
        if displayed_discount + 1.0 < MIN_DISCOUNT:
            return None

    image_url = parser.meta.get("og:image") or parser.meta.get("first_image")
    if image_url:
        image_url = urljoin(url, image_url)
    status_text = ""
    if "sofort verfügbar" in text.lower():
        status_text = "Сразу доступен"
    elif "ausverkauft" in text.lower():
        status_text = "Распродан"
    elif "nicht verfügbar" in text.lower():
        status_text = "Нет в наличии"

    return {
        "title": title,
        "url": url,
        "image": image_url,
        "old_price": round(old_price, 2),
        "current_price": round(current_price, 2),
        "discount": round(calculated_discount),
        "availability": status_text or "Наличие уточняйте на сайте",
    }


def main() -> int:
    collected_at = datetime.now(timezone.utc).isoformat()
    source_errors: list[str] = []
    product_urls: set[str] = set()
    successful_sources = 0

    for source in SOURCES:
        try:
            html = fetch(source)
            successful_sources += 1
            page = parse_page(html)
            for raw in page.links:
                product_url = clean_url(raw, source)
                if product_url:
                    product_urls.add(product_url)
        except Exception as exc:
            source_errors.append(str(exc))
        time.sleep(0.35)

    if successful_sources == 0:
        raise RuntimeError("Все страницы Cyberport недоступны; прежний каталог сохранён.")
    if not product_urls:
        raise RuntimeError("На страницах Cyberport не найдено ни одной карточки товара; прежний каталог сохранён.")

    candidates = sorted(product_urls)[:MAX_PRODUCTS_TO_CHECK]
    products: list[dict] = []
    product_errors: list[str] = []
    checked = 0

    for product_url in candidates:
        try:
            item = read_product(product_url)
            checked += 1
            if item:
                products.append(item)
        except Exception as exc:
            product_errors.append(str(exc))
        time.sleep(0.25)

    # If all PDP requests failed, do not replace a previously useful catalogue
    # with an empty file. A successful scan with no 50%+ deals is allowed.
    if checked == 0:
        raise RuntimeError("Не удалось проверить ни одной карточки товара; прежний каталог сохранён.")

    products.sort(key=lambda product: (-product["discount"], product["current_price"], product["title"]))
    result = {
        "store": "CYBERPORT",
        "minimum_discount": MIN_DISCOUNT,
        "collected_at": collected_at,
        "source_pages": SOURCES,
        "products_discovered": len(product_urls),
        "products_checked": checked,
        "products_found": len(products),
        "products": products,
        "warnings": source_errors + product_errors[:20],
        "note": (
            "Показаны только товары, у которых на странице Cyberport подтверждены "
            "старая цена, текущая цена и скидка не менее 50%. "
            "Публичные акции и Outlet могут не содержать весь ассортимент магазина."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Cyberport: найдено {len(product_urls)} карточек, проверено {checked}, "
        f"скидок от 50%: {len(products)}."
    )
    if result["warnings"]:
        print(f"Предупреждений: {len(result['warnings'])}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ОШИБКА: {error}", file=sys.stderr)
        raise SystemExit(1)
