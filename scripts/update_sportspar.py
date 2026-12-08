#!/usr/bin/env python3
"""Collect live SportSpar category listings and keep verified discounts >= 50%."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

from playwright.sync_api import sync_playwright

ROOT = "https://www.sportspar.de"
OUTPUT = Path(os.environ.get("SPORTSPAR_OUTPUT", "sportspar/sportspar-products.json"))
MIN_DISCOUNT = 50.0
MAX_CATEGORY_URLS = 220
MAX_LISTING_PAGES = 1400
MAX_UNKNOWN_PAGES_PER_CATEGORY = 60
PAGE_TIMEOUT_MS = 35000
SMART_WAIT_TIMEOUT_MS = 8000
WORKER_COUNT = 3

# Top-level product departments and important category branches.
# The navigation discovery below adds all deeper product categories.
SEED_CATEGORIES = [
    "/aktionen", "/deal", "/topseller", "/top-100", "/mode-sportswear",
    "/weitere-sportarten", "/fussball", "/fitness", "/schuhe",
    "/tierbedarf", "/game-fun", "/arbeitsequipment", "/reisegepaeck",
    "/e-sports", "/balkon-garten", "/baby", "/colabos", "/kostueme",
    "/home-gym", "/schaukeln", "/wellness-massage", "/camping-collection",
    "/kindheitshelden", "/multipacks",
    "/mode-sportswear/herrenbekleidung",
    "/mode-sportswear/herrenbekleidung/sweatshirts-pullover",
    "/mode-sportswear/herrenbekleidung/hosen",
    "/mode-sportswear/herrenbekleidung/jacken",
    "/mode-sportswear/herrenbekleidung/hemden-polo-shirts",
    "/mode-sportswear/herrenbekleidung/t-shirts",
    "/mode-sportswear/herrenbekleidung/shorts",
    "/mode-sportswear/herrenbekleidung/trainingsanzuege",
    "/mode-sportswear/herrenbekleidung/unterwaesche",
    "/mode-sportswear/herrenbekleidung/herren-socken",
    "/mode-sportswear/herrenbekleidung/arbeitsbekleidung",
    "/mode-sportswear/damenbekleidung",
    "/mode-sportswear/damenbekleidung/damen-sweatshirts",
    "/mode-sportswear/damenbekleidung/damen-shirts",
    "/mode-sportswear/damenbekleidung/damen-hosen",
    "/mode-sportswear/damenbekleidung/damen-jacken",
    "/mode-sportswear/damenbekleidung/damen-unterwaesche",
    "/mode-sportswear/damenbekleidung/damen-socken",
    "/mode-sportswear/kinderbekleidung",
    "/mode-sportswear/accessoires",
    "/mode-sportswear/herrenschuhe",
    "/mode-sportswear/damenschuhe",
    "/mode-sportswear/kinderschuhe",
    "/weitere-sportarten/laufsport/laufschuhe",
]
EXCLUDED_TOP_LEVEL = {
    "account", "checkout", "search", "note", "wishlist", "register", "login",
    "newsletter", "kontakt", "kontaktformular", "datenschutz", "impressum",
    "agb", "widerruf", "versand", "zahlung", "service", "faq", "blog",
    "jobs-und-stellenangebote", "ueber-uns", "presse", "cart", "warenkorb",
    "widgets", "bundles", "detail", "media", "sparclub", "club", "hilfe",
    "retoure", "lieferung", "zahlungsmethoden", "cat", "magazin",
}

PRICE_RE = re.compile(r"(?<!\d)(\d{1,5}(?:\.\d{3})*[.,]\d{2})(?!\d)")
DISCOUNT_RE = re.compile(r"[-−–]\s*(\d{1,3}(?:[.,]\d+)?)\s*%")
PAGE_RE = re.compile(r"\b(\d{1,4})\s*von\s*(\d{1,4})\b", re.IGNORECASE)

CARD_EXTRACT_JS = r"""
() => {
  const discountRe = /[-−–]\s*(\d{1,3}(?:[.,]\d+)?)\s*%/;
  const priceRe = /\d{1,5}(?:\.\d{3})*[.,]\d{2}\s*€/;
  const excluded = new Set([
    'account','checkout','search','note','wishlist','register','login','newsletter',
    'kontakt','kontaktformular','datenschutz','impressum','agb','widerruf','versand',
    'zahlung','service','faq','blog','jobs-und-stellenangebote','ueber-uns','presse',
    'cart','warenkorb','widgets','bundles','detail','media','sparclub','club','hilfe'
  ]);
  const productUrl = (href) => {
    try {
      const u = new URL(href, location.href);
      if (!['sportspar.de','www.sportspar.de'].includes(u.hostname)) return null;
      const parts = u.pathname.split('/').filter(Boolean);
      // SportSpar product detail links use a single long slug. Multi-segment
      // URLs are category/content routes and must not be treated as products.
      if (parts.length !== 1 || parts[0].length < 12 || excluded.has(parts[0].toLowerCase())) return null;
      return u.origin + u.pathname.replace(/\/+$/, '');
    } catch (_) { return null; }
  };

  const anchors = Array.from(document.querySelectorAll('a[href]')).filter(a => productUrl(a.href));
  const result = new Map();

  for (const anchor of anchors) {
    const url = productUrl(anchor.href);
    if (!url) continue;

    let card = null;
    let cardText = '';
    let node = anchor;
    for (let depth = 0; node && depth < 12; depth++, node = node.parentElement) {
      const text = (node.innerText || node.textContent || '').replace(/\\s+/g,' ').trim();
      if (text.length > 1500) continue;
      if (!discountRe.test(text) || !priceRe.test(text)) continue;

      // Avoid grabbing a whole page/slider that contains several product cards.
      const linkedProducts = new Set(
        Array.from(node.querySelectorAll('a[href]')).map(a => productUrl(a.href)).filter(Boolean)
      );
      if (linkedProducts.size > 1) continue;

      card = node;
      cardText = text;
      break;
    }
    if (!card) continue;

    const discount = cardText.match(discountRe);
    if (!discount) continue;
    const sameProductLinks = Array.from(card.querySelectorAll('a[href]'))
      .filter(a => productUrl(a.href) === url);
    const title = sameProductLinks
      .map(a => (a.innerText || a.getAttribute('title') || a.getAttribute('aria-label') || '').replace(/\s+/g,' ').trim())
      .filter(Boolean)
      .sort((a,b) => b.length-a.length)[0]
      || anchor.getAttribute('title')
      || anchor.getAttribute('aria-label')
      || (anchor.innerText || '').trim();
    if (!title || title.length < 4) continue;

    const img = card.querySelector('img');
    let image = img ? (
      img.getAttribute('data-src') || img.getAttribute('data-lazy-src') ||
      img.getAttribute('data-original') || img.getAttribute('src') || ''
    ) : '';
    if (!image && img && img.getAttribute('srcset')) {
      image = img.getAttribute('srcset').split(',')[0].trim().split(/\s+/)[0];
    }
    try { image = image ? new URL(image, location.href).href : ''; } catch (_) {}

    // Keep the whole badge ("-62%"), not only the number ("62").
    const record = {url,title,card_text:cardText,discount_text:discount[0],image};
    const old = result.get(url);
    if (!old || record.title.length > old.title.length) result.set(url,record);
  }

  const bodyText = document.body?.innerText || '';
  const hasItemsPerPage = /Artikel\\s+pro\\s+Seite/i.test(bodyText);
  const paginationSelectors = [
    '.pagination-nav', '.pagination', '.pagination--list', '.listing--paging',
    '.page-nav', '[class*="pagination"]', '[aria-label*="pagination" i]'
  ];
  const paginationText = Array.from(document.querySelectorAll(paginationSelectors.join(',')))
    .map(el => (el.innerText || '').replace(/\s+/g,' ').trim())
    .filter(Boolean)
    .join(' | ');

  const pageLinks = Array.from(document.querySelectorAll('a[href]')).map(a => a.href);
  const productLinks = Array.from(new Set(anchors.map(a => productUrl(a.href)).filter(Boolean)));
  return {
    products: Array.from(result.values()),
    product_links: productLinks,
    product_card_count: result.size,
    h1: (document.querySelector('h1')?.innerText || document.title || '').trim(),
    page_url: location.href,
    title: document.title,
    has_items_per_page: hasItemsPerPage,
    pagination_text: paginationText,
    body_text: bodyText.slice(0, 12000),
    page_links: pageLinks
  };
}
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_number(value: str | None) -> float | None:
    if not value:
        return None
    try:
        if "," in value:
            return float(value.replace(".", "").replace(",", "."))
        return float(value)
    except ValueError:
        return None


def parse_prices(card_text: str) -> tuple[float | None, float | None]:
    matches = list(PRICE_RE.finditer(card_text))
    values = [parse_number(match.group(1)) for match in matches]
    values = [value for value in values if value is not None]
    if not values:
        return None, None

    current_price = values[0]
    old_price = None
    statt = re.search(r"\bstatt\b", card_text, re.IGNORECASE)
    if statt:
        old_match = PRICE_RE.search(card_text, statt.end())
        if old_match:
            old_price = parse_number(old_match.group(1))
    if old_price is None and len(values) >= 2:
        old_price = values[1]
    return current_price, old_price


def make_page_url(base_url: str, page_number: int) -> str:
    parts = urlsplit(base_url)
    query = parse_qs(parts.query, keep_blank_values=True)
    query["p"] = [str(page_number)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), ""))


def discover_page_info(page) -> tuple[int | None, int | None, dict]:
    """Read page count from the visible pager and individual text nodes."""
    data = page.evaluate(
        """() => {
          const body = document.body?.innerText || '';
          const leafText = Array.from(document.querySelectorAll('body *'))
            .filter(el => el.children.length === 0)
            .map(el => (el.textContent || '').replace(/\s+/g, ' ').trim())
            .filter(Boolean)
            .join(' ');
          const textCandidates = Array.from(document.querySelectorAll('body *'))
            .map(el => (el.textContent || '').replace(/\\s+/g, ' ').trim())
            .filter(text => text.length > 0 && text.length < 100 && /\\bvon\\b/i.test(text));
          const pageCounterCandidates = Array.from(document.querySelectorAll('body *'))
            .map(el => (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim())
            .filter(text => /^\\d{1,4}\\s+von\\s+\\d{1,4}$/i.test(text))
            .slice(0, 30);
          const selectors = [
            '.pagination-nav','.pagination','.pagination--list','.listing--paging',
            '.page-nav','[class*="pagination"]','[aria-label*="pagination" i]',
            '[class*="paging"]','[class*="page-counter"]','[class*="pagecount"]'
          ];
          const paginationText = Array.from(document.querySelectorAll(selectors.join(',')))
            .map(el => (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim())
            .filter(Boolean)
            .join(' | ');
          const pageLinks = Array.from(document.querySelectorAll('a[href]')).map(a => a.href);
          const counterText = [body, leafText, ...textCandidates, paginationText].join(' | ');
          return {
            body,
            leafText,
            counterText,
            pageCounterText: pageCounterCandidates.join(' | '),
            paginationText,
            hasItemsPerPage: /Artikel\s+pro\s+Seite/i.test(counterText),
            pageLinks,
            currentUrl: location.href
          };
        }"""
    )

    marker_text = data.get("paginationText") or ""
    page_counter_text = data.get("pageCounterText") or ""

    def parse_exact_counter(text: str):
        matches = []
        for candidate in text.split("|"):
            normalized = re.sub(r"\s+", " ", candidate.replace("\xa0", " ")).strip()
            match = re.fullmatch(r"(\d{1,4})\s*von\s*(\d{1,4})", normalized, re.IGNORECASE)
            if match:
                current, total = int(match.group(1)), int(match.group(2))
                if current > 0 and total >= current:
                    matches.append((current, total))
        return matches[-1] if matches else None

    counter = parse_exact_counter(page_counter_text)
    if counter is None:
        counter = parse_exact_counter(marker_text)

    if counter is not None:
        current, total = counter
        return current, total, data

    return None, None, data

def collect_category_candidates(page) -> list[str]:
    page.goto(ROOT + "/", wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
    try:
        page.wait_for_function(
            """() => {
              const body = document.body?.innerText || '';
              const hasProductLink = Array.from(document.querySelectorAll('a[href]')).some(a => {
                try {
                  const u = new URL(a.href, location.href);
                  const parts = u.pathname.split('/').filter(Boolean);
                  return ['sportspar.de','www.sportspar.de'].includes(u.hostname) && parts.length === 1 && parts[0].length >= 12;
                } catch (_) { return false; }
              });
              return hasProductLink || /Artikel\\s+pro\\s+Seite/i.test(body) || !!document.querySelector('[class*="pagination"], .pagination-nav');
            }""",
            timeout=SMART_WAIT_TIMEOUT_MS,
        )
    except Exception:
        # Some valid empty categories have no product cards or pager; continue after the smart-wait timeout.
        pass
    raw_links = page.locator("a[href]").evaluate_all(
        """els => els.map(a => ({
          href: a.href,
          inNav: !!a.closest('nav, header, .navigation-main, .main-navigation, .main-navigation-menu'),
          text: (a.innerText || a.getAttribute('title') || '').trim()
        }))"""
    )

    candidates: set[str] = {ROOT + path for path in SEED_CATEGORIES}
    for item in raw_links:
        try:
            parts = urlsplit(item["href"])
            if parts.hostname not in ("sportspar.de", "www.sportspar.de"):
                continue
            segments = [part for part in parts.path.split("/") if part]
            if len(segments) < 2 or len(segments) > 5:
                continue
            if segments[0].lower() in EXCLUDED_TOP_LEVEL:
                continue
            if item.get("inNav"):
                candidates.add(ROOT + "/" + "/".join(segments))
        except Exception:
            continue

    result = sorted(candidates)
    if len(result) > MAX_CATEGORY_URLS:
        seeds = {ROOT + path for path in SEED_CATEGORIES}
        others = [url for url in result if url not in seeds]
        others.sort(key=lambda url: (url.count("/"), len(url)), reverse=True)
        result = sorted(seeds) + others[: max(0, MAX_CATEGORY_URLS - len(seeds))]
    return result


def navigate(page, url: str) -> None:
    last_error = None
    for attempt in range(2):
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
            try:
                page.wait_for_function(
                    """() => {
                      const body = document.body?.innerText || '';
                      const hasProductLink = Array.from(document.querySelectorAll('a[href]')).some(a => {
                        try {
                          const u = new URL(a.href, location.href);
                          const parts = u.pathname.split('/').filter(Boolean);
                          return ['sportspar.de','www.sportspar.de'].includes(u.hostname) && parts.length === 1 && parts[0].length >= 12;
                        } catch (_) { return false; }
                      });
                      const hasDiscount = /[-−–]\\s*\\d{1,3}(?:[.,]\\d+)?\\s*%/.test(body);
                      return hasProductLink || hasDiscount || /Artikel\\s+pro\\s+Seite/i.test(body) || !!document.querySelector('[class*="pagination"], .pagination-nav');
                    }""",
                    timeout=SMART_WAIT_TIMEOUT_MS,
                )
            except Exception:
                pass
            if response is not None and response.status >= 400:
                raise RuntimeError(f"HTTP {response.status}")
            title = page.title()
            body = page.locator("body").inner_text(timeout=6000)
            if (
                "Attention Required!" in title
                or "Sorry, you have been blocked" in body
                or "Access denied" in body
            ):
                raise RuntimeError("Anti-bot protection blocked the listing page")
            return
        except Exception as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(1)
    raise RuntimeError(f"{url}: {last_error}")


def extract_products(page) -> tuple[list[dict], int, str, bool, dict]:
    data = page.evaluate(CARD_EXTRACT_JS)
    products: list[dict] = []
    for raw in data.get("products", []):
        match = DISCOUNT_RE.search(raw.get("discount_text", ""))
        if not match:
            continue
        discount = float(match.group(1).replace(",", "."))
        if discount < MIN_DISCOUNT:
            continue
        current_price, old_price = parse_prices(raw.get("card_text", ""))
        if current_price is None or current_price <= 0:
            continue
        if old_price is not None and old_price <= current_price:
            old_price = None

        products.append({
            "title": raw["title"],
            "url": raw["url"],
            "image": raw.get("image") or None,
            "current_price": round(current_price, 2),
            "old_price": round(old_price, 2) if old_price is not None else None,
            "discount": round(discount, 1),
            "category": data.get("h1") or "SportSpar",
            "source_category_url": data.get("page_url") or page.url,
            "checked_at": utc_now(),
        })
    return (
        products,
        int(data.get("product_card_count") or 0),
        data.get("h1") or "",
        bool(data.get("has_items_per_page")),
        data,
    )


def load_previous() -> dict:
    try:
        return json.loads(OUTPUT.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def merge_products(*groups: list[dict]) -> list[dict]:
    by_url: dict[str, dict] = {}
    for group in groups:
        for product in group:
            url = product.get("url")
            if url:
                by_url[url] = product
    return sorted(
        by_url.values(),
        key=lambda item: (-float(item.get("discount") or 0), item.get("title", "").casefold()),
    )


def main() -> int:
    started = utc_now()
    previous = load_previous()
    previous_products = previous.get("products", []) if isinstance(previous.get("products"), list) else []

    warnings: list[str] = []
    found_by_url: dict[str, dict] = {}
    scanned_categories: list[dict] = []
    category_urls: list[str] = []
    categories_scanned = 0
    listing_pages_scanned = 0
    recognized_listings = 0
    complete = True
    debug_count = 0

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="de-DE",
            viewport={"width": 1440, "height": 1000},
        )
        page = context.new_page()
        page.set_default_navigation_timeout(PAGE_TIMEOUT_MS)
        page.route(
            "**/*",
            lambda route: route.abort()
            if route.request.resource_type in ("image", "font", "media")
            else route.continue_(),
        )

        try:
            category_urls = collect_category_candidates(page)
            shard = os.environ.get("SPORTSPAR_SHARD")
            if shard is not None:
                shard_index = int(shard)
                category_urls = category_urls[shard_index::WORKER_COUNT]
                print(f"SportSpar worker {shard_index + 1}/{WORKER_COUNT}: assigned {len(category_urls)} categories")
            print(f"SportSpar: discovered/assigned {len(category_urls)} category navigation URLs")
            print("SportSpar category sample: " + json.dumps(category_urls[:30], ensure_ascii=False))

            for category_url in category_urls:
                if listing_pages_scanned >= MAX_LISTING_PAGES:
                    complete = False
                    warnings.append(f"Reached MAX_LISTING_PAGES={MAX_LISTING_PAGES}; crawl was capped.")
                    break

                try:
                    navigate(page, category_url)
                    first_items, product_card_count, category_title, has_items_per_page, card_data = extract_products(page)
                    current_page, total_pages, page_data = discover_page_info(page)
                    product_links_page1 = set(card_data.get("product_links") or [])
                    product_link_count = len(product_links_page1)
                    is_catalogue = (
                        has_items_per_page
                        or product_card_count > 0
                        or product_link_count > 0
                        or total_pages is not None
                    )

                    # SportSpar's visible category pages sometimes omit the per-page
                    # label in browser text. A parsed discounted product card is also
                    # reliable evidence that this URL is a catalogue listing.
                    if not is_catalogue:
                        if debug_count < 18:
                            print(
                                f"SKIP non-listing: {category_url} | title={page.title()[:80]!r} "
                                f"| product_cards={product_card_count} | pager={str(page_data.get('paginationText',''))[:100]!r}"
                            )
                            debug_count += 1
                        continue

                    # A genuine listing can have no discounted cards on page 1.
                    # The pagination counter is enough to confirm the category;
                    # zero qualifying discounts is a valid result, not a crawl error.

                    recognized_listings += 1
                    categories_scanned += 1
                    listing_pages_scanned += 1

                    unknown_pagination = total_pages is None
                    page_limit = total_pages if total_pages is not None else MAX_UNKNOWN_PAGES_PER_CATEGORY
                    if unknown_pagination:
                        print(
                            f"  PAGE COUNT NOT FOUND: {category_url}; "
                            "will probe page URLs until the product list repeats or ends"
                        )
                    if current_page not in (None, 1):
                        complete = False
                        warnings.append(f"Expected page 1 but page shows {current_page}: {category_url}")

                    category_record = {
                        "url": category_url,
                        "title": category_title or category_url,
                        "pages_detected": total_pages,
                        "pages_scanned": 1,
                        "products_50plus_page1": len(first_items),
                    }
                    scanned_categories.append(category_record)
                    for product in first_items:
                        found_by_url[product["url"]] = product

                    print(
                        f"LISTING {categories_scanned}: {category_url} | pages={total_pages} "
                        f"| product_cards={product_card_count} | deals50+={len(first_items)}"
                    )
                    if total_pages == 1 and current_page is None and debug_count < 18:
                        print(
                            f"PAGEINFO DEBUG: {category_url} | "
                            f"pager={str(page_data.get('paginationText',''))[:200]!r} | "
                            f"has_items_per_page={has_items_per_page}"
                        )
                        debug_count += 1

                    seen_product_links = set(product_links_page1)
                    pagination_stop_confirmed = False

                    for page_number in range(2, page_limit + 1):
                        if listing_pages_scanned >= MAX_LISTING_PAGES:
                            complete = False
                            warnings.append(f"Reached MAX_LISTING_PAGES={MAX_LISTING_PAGES}; crawl was capped.")
                            break
                        target_url = make_page_url(category_url, page_number)
                        try:
                            navigate(page, target_url)
                            actual_page, actual_total, next_page_data = discover_page_info(page)
                            if actual_page is not None and actual_page != page_number:
                                raise RuntimeError(
                                    f"Pagination mismatch: requested {page_number}, site shows {actual_page}"
                                )
                            if total_pages is not None and actual_total is not None and actual_total != total_pages:
                                raise RuntimeError(
                                    f"Page count changed during scan ({total_pages} -> {actual_total})"
                                )

                            items, sub_card_count, _, has_page_control, raw_page = extract_products(page)
                            next_product_links = set(raw_page.get("product_links") or [])
                            new_product_links = next_product_links - seen_product_links

                            # Shopware can ignore an unsupported page parameter or return
                            # the last page again. A repeated/empty product-link set marks
                            # the end when no authoritative page counter exists.
                            if not next_product_links or not new_product_links:
                                if unknown_pagination:
                                    pagination_stop_confirmed = True
                                    print(
                                        f"  END PAGINATION: {category_url} at requested page {page_number}; "
                                        "no new product links"
                                    )
                                    break
                                complete = False
                                warnings.append(
                                    f"Expected page {page_number}/{total_pages} but it contained no new product links: {target_url}"
                                )
                                break

                            seen_product_links.update(next_product_links)
                            for product in items:
                                found_by_url[product["url"]] = product
                            listing_pages_scanned += 1
                            category_record["pages_scanned"] += 1
                            print(
                                f"  PAGE {page_number}/{total_pages or 'unknown'}: "
                                f"product_links={len(next_product_links)} new_links={len(new_product_links)} "
                                f"| deals50+={len(items)}"
                            )
                        except Exception as exc:
                            message = str(exc)
                            if unknown_pagination and ("HTTP 404" in message or "HTTP 410" in message):
                                pagination_stop_confirmed = True
                                print(f"  END PAGINATION: {category_url}; HTTP 404/410 at page {page_number}")
                                break
                            complete = False
                            warnings.append(f"{target_url}: {message[:240]}")
                            print(f"WARNING page: {target_url} | {message[:180]}")
                            break

                    if unknown_pagination and not pagination_stop_confirmed:
                        complete = False
                        warnings.append(
                            f"Could not confirm the end of pagination for {category_url}; "
                            f"probed up to {page_limit} pages."
                        )
                    time.sleep(0.08)
                except Exception as exc:
                    message = str(exc)
                    if "HTTP 404" in message or "HTTP 410" in message:
                        continue
                    complete = False
                    warnings.append(message[:320])
                    print(f"WARNING category: {message[:220]}")

        finally:
            context.close()
            browser.close()

    found = list(found_by_url.values())
    if recognized_listings == 0:
        complete = False
        warnings.append("No SportSpar product listing pages were recognised.")
    if complete and not found and os.environ.get("SPORTSPAR_SHARD") is None:
        complete = False
        warnings.append("A complete scan returned zero products with a 50%+ discount; previous data retained.")

    if complete:
        products = merge_products(found)
        status = "complete"
        message = (
            f"Полный обход: проверено категорий {categories_scanned}, страниц каталога {listing_pages_scanned}. "
            f"Найдено актуальных товаров со скидкой 50%+: {len(products)}."
        )
    else:
        products = merge_products(previous_products, found)
        status = "partial" if products else "blocked"
        message = (
            f"Сбор SportSpar не завершён полностью. Найдено в текущем запуске: {len(found)} товаров 50%+. "
            "Предыдущий список сохранён; полнота не подтверждена."
        )

    result = {
        "store": "SportSpar",
        "source": ROOT,
        "minimum_discount": MIN_DISCOUNT,
        "collection_status": status,
        "collection_message": message,
        "checked_at": utc_now(),
        "scan_started_at": started,
        "categories_discovered": len(category_urls),
        "categories_scanned": categories_scanned,
        "listing_pages_scanned": listing_pages_scanned,
        "recognized_listings": recognized_listings,
        "products_found_this_scan": len(found),
        "products_count": len(products),
        "warnings": warnings[:100],
        "categories": scanned_categories,
        "products": products,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("SPORTSPAR COLLECTION SUMMARY")
    print(json.dumps({key: result[key] for key in (
        "collection_status", "collection_message", "categories_discovered",
        "categories_scanned", "listing_pages_scanned", "recognized_listings",
        "products_found_this_scan", "products_count", "warnings"
    )}, ensure_ascii=False, indent=2))
    return 0


def run_parallel() -> int:
    """Run three isolated browser workers; each owns its Playwright process/context."""
    previous = load_previous()
    previous_products = previous.get("products", []) if isinstance(previous.get("products"), list) else []
    worker_results = []
    with tempfile.TemporaryDirectory(prefix="sportspar-scan-") as temp_dir:
        processes = []
        for shard in range(WORKER_COUNT):
            worker_output = str(Path(temp_dir) / f"worker-{shard}.json")
            env = os.environ.copy()
            env["SPORTSPAR_SHARD"] = str(shard)
            env["SPORTSPAR_OUTPUT"] = worker_output
            env["SPORTSPAR_WORKER"] = "1"
            processes.append((shard, worker_output, subprocess.Popen([sys.executable, str(Path(__file__).resolve())], env=env)))

        all_ok = True
        for shard, worker_output, process in processes:
            return_code = process.wait()
            if return_code != 0 or not Path(worker_output).exists():
                all_ok = False
                print(f"SportSpar worker {shard + 1} failed (exit={return_code})")
                continue
            try:
                worker_results.append(json.loads(Path(worker_output).read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError) as exc:
                all_ok = False
                print(f"SportSpar worker {shard + 1} produced invalid output: {exc}")

    merged_found = merge_products(*[r.get("products", []) for r in worker_results])
    categories = [c for r in worker_results for c in r.get("categories", [])]
    warnings = [w for r in worker_results for w in r.get("warnings", [])]
    categories_discovered = max((r.get("categories_discovered", 0) for r in worker_results), default=0)
    categories_scanned = sum(r.get("categories_scanned", 0) for r in worker_results)
    pages_scanned = sum(r.get("listing_pages_scanned", 0) for r in worker_results)
    recognized = sum(r.get("recognized_listings", 0) for r in worker_results)
    all_complete = all_ok and len(worker_results) == WORKER_COUNT and all(r.get("collection_status") == "complete" for r in worker_results)

    if recognized == 0:
        all_complete = False
        warnings.append("No SportSpar product listing pages were recognised across the three workers.")
    if all_complete and merged_found:
        products = merged_found
        status = "complete"
        message = (f"Полный параллельный обход: проверено категорий {categories_scanned}, "
                   f"страниц каталога {pages_scanned}. Найдено актуальных товаров со скидкой 50%+: {len(products)}.")
    else:
        products = merge_products(previous_products, merged_found)
        status = "partial" if products else "blocked"
        message = (f"Параллельный сбор не завершён полностью. Найдено в текущем запуске: {len(merged_found)} товаров 50%+. "
                   "Предыдущий список сохранён; полнота не подтверждена.")
        if not all_ok:
            warnings.append("Один или несколько параллельных сборщиков завершились с ошибкой.")

    result = {
        "store": "SportSpar", "source": ROOT, "minimum_discount": MIN_DISCOUNT,
        "collection_status": status, "collection_message": message,
        "checked_at": utc_now(), "categories_discovered": categories_discovered,
        "categories_scanned": categories_scanned, "listing_pages_scanned": pages_scanned,
        "recognized_listings": recognized, "products_found_this_scan": len(merged_found),
        "products_count": len(products), "workers": WORKER_COUNT,
        "warnings": warnings[:100], "categories": categories, "products": products,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print("SPORTSPAR PARALLEL COLLECTION SUMMARY")
    print(json.dumps({k: result[k] for k in ("collection_status", "collection_message", "workers",
        "categories_discovered", "categories_scanned", "listing_pages_scanned",
        "products_found_this_scan", "products_count", "warnings")}, ensure_ascii=False, indent=2))
    # A bounded/uncertain pagination result is still useful: publish the merged
    # fresh + previous catalogue, but keep collection_status="partial" and
    # its warnings visible. Fail only when the worker fleet itself failed or
    # no listing pages were recognised at all.
    publishable = all_ok and len(worker_results) == WORKER_COUNT and recognized > 0
    if not all_complete and publishable:
        print("Partial catalogue is publishable; collection_status remains 'partial'.")
    return 0 if publishable else 1


if __name__ == "__main__":
    if os.environ.get("SPORTSPAR_WORKER") == "1":
        raise SystemExit(main())
    raise SystemExit(run_parallel())
