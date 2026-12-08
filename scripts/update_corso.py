#!/usr/bin/env python3
"""Collect CORSO products visible to the authenticated customer account.

Credentials are read only from CORSO_EMAIL and CORSO_PASSWORD environment variables.
The script never prints credentials or saves browser cookies.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode

from playwright.sync_api import sync_playwright

ROOT = "https://corso.de"
LOGIN_URL = ROOT + "/customer/account/login/referer/aHR0cHM6Ly9jb3Jzby5kZS9jdXN0b21lci9hY2NvdW50L2luZGV4Lw~~/"
OUTPUT = Path("corso/corso-products.json")
MIN_DISCOUNT = 50.0
MAX_CATEGORIES = 100
MAX_INITIAL_CATEGORIES = 80
MAX_PRODUCTS_TO_VISIT = 250
PRODUCT_PATH_RE = re.compile(r"^/.+\.html$", re.IGNORECASE)
TIMEOUT = 15000
WAIT = 3000
MAX_RUNTIME_SECONDS = 8 * 60

SEED_CATEGORIES = [
    "/aktionen.html", "/neu.html", "/damen.html", "/neu/neue-herrenmode.html",
    "/kinder/schuhe.html",
]
EXCLUDED = {
    "account", "login", "logout", "register", "registrierung", "warenkorb",
    "cart", "checkout", "kontakt", "impressum", "datenschutz", "agb",
    "widerruf", "versand", "zahlung", "hilfe", "newsletter", "search",
}

EXTRACT_JS = r"""
() => {
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const pricePattern = /(\d{1,5}(?:[.,]\d{3})*[.,]\d{2})\s*€/g;
  const discountPattern = /[-−–]\s*(\d{1,3}(?:[.,]\d+)?)\s*%/;
  const products = [];
  const seen = new Set();

  function parsePrice(s) {
    if (!s) return null;
    const n = Number(s.replace(/\./g, '').replace(',', '.'));
    return Number.isFinite(n) ? n : null;
  }
  function sameHostUrl(href) {
    try {
      const u = new URL(href, location.href);
      if (u.hostname !== 'corso.de' && u.hostname !== 'www.corso.de') return null;
      if (!/^https?:$/.test(u.protocol)) return null;
      const path = u.pathname.toLowerCase();
      if (/\.(pdf|jpg|jpeg|png|webp|svg)$/i.test(path)) return null;
      const first = path.split('/').filter(Boolean)[0] || '';
      if (['account','login','logout','register','registrierung','warenkorb','cart','checkout','kontakt','impressum','datenschutz','agb','widerruf','versand','zahlung','hilfe','newsletter','search','brands','catalog','brand'].includes(first)) return null;
      if (u.searchParams.has('brand') || u.searchParams.has('manufacturer')) return null;
      return u.origin + u.pathname.replace(/\/+$/, '') + (u.search || '');
    } catch (_) { return null; }
  }

  const cardSelectors = [
    '.product-item-info', '.product-item', '.product--box', '.product-box',
    '.product-list-item', '[data-product-id]', '[class*="product-card"]',
    '[class*="product-box"]', '[class*="product-item"]', '[class*="product"]'
  ];
  const cards = [];
  for (const selector of cardSelectors) {
    for (const el of document.querySelectorAll(selector)) {
      if (el.querySelector('a[href]') && (el.innerText || '').length < 5000) cards.push(el);
    }
    if (cards.length) break;
  }

  for (const card of cards) {
    const links = Array.from(card.querySelectorAll('a[href]'))
      .map(a => ({url: sameHostUrl(a.href), text: clean(a.innerText || a.title || a.getAttribute('aria-label'))}))
      .filter(x => x.url && /\.html$/i.test(new URL(x.url).pathname) && (new URL(x.url).pathname.split('/').filter(Boolean).length >= 1));
    if (!links.length) continue;
    const text = clean(card.innerText || card.textContent);
    const discount = text.match(discountPattern);
    const imageEl = card.querySelector('img');
    let image = imageEl ? (imageEl.getAttribute('data-src') || imageEl.getAttribute('data-lazy-src') || imageEl.currentSrc || imageEl.src || '') : '';
    try { image = image ? new URL(image, location.href).href : ''; } catch (_) { image = ''; }
    const titleEl = card.querySelector('[itemprop="name"], .product-name, .product--title, h2, h3, [class*="title"]');
    const title = clean(titleEl?.innerText || titleEl?.textContent || links[0].text || imageEl?.alt);
    if (!title || title.length < 3) continue;
    const prices = [];
    let m;
    while ((m = pricePattern.exec(text)) !== null) prices.push(parsePrice(m[1]));
    const validPrices = prices.filter(x => x !== null && x > 0);
    const url = links[0].url;
    if (seen.has(url)) continue;
    seen.add(url);
    products.push({
      title, url, image: image || null,
      current_price: validPrices[0] ?? null,
      old_price: validPrices.length > 1 ? validPrices[1] : null,
      discount: discount ? Number(discount[1].replace(',', '.')) : null,
      raw_text: text.slice(0, 1200)
    });
  }

  const productLinks = Array.from(document.querySelectorAll('a[href]'))
    .filter(a => a.closest('.product-item-info, .product-item, .product--box, .product-box, .product-list-item, [data-product-id], [class*="product-card"], [class*="product-box"], [class*="product-item"]'))
    .map(a => sameHostUrl(a.href)).filter(Boolean)
    .filter(u => /\.html$/i.test(new URL(u).pathname));
  const navLinks = Array.from(document.querySelectorAll('nav a[href], header a[href], .navigation a[href], .main-navigation a[href]'))
    .map(a => sameHostUrl(a.href)).filter(Boolean);
  const categoryLinks = Array.from(document.querySelectorAll('a[href]'))
    .map(a => sameHostUrl(a.href)).filter(Boolean)
    .filter(u => /\.html(?:\?|$)/i.test(u) && !/^\/c\d+-\d+-.+\.html(?:\?|$)/i.test(new URL(u).pathname + new URL(u).search));
  const paginationLinks = Array.from(document.querySelectorAll('a[rel="next"], .pages a.next, .pages-items a, .pagination a, a[href*="?p="], a[href*="&p="]'))
    .map(a => sameHostUrl(a.href)).filter(Boolean)
    .filter(u => new URL(u).searchParams.has('p'));
  const ld = [];
  for (const node of document.querySelectorAll('script[type="application/ld+json"]')) {
    try { ld.push(JSON.parse(node.textContent)); } catch (_) {}
  }
  return {
    url: location.href,
    title: clean(document.querySelector('h1')?.innerText || document.title),
    products, product_links: Array.from(new Set(productLinks)),
    nav_links: Array.from(new Set(navLinks)), category_links: Array.from(new Set(categoryLinks)),
    pagination_links: Array.from(new Set(paginationLinks)), json_ld: ld,
    diagnostics: {
      anchor_count: document.querySelectorAll('a[href]').length,
      productish_element_count: document.querySelectorAll('[class*="product"], [data-product-id], [itemtype*="Product"]').length,
      card_selector_counts: Object.fromEntries(cardSelectors.map(sel => [sel, document.querySelectorAll(sel).length])),
      html_anchor_samples: Array.from(document.querySelectorAll('a[href]')).map(a => ({href: a.href, text: clean(a.innerText || a.title)})).filter(x => /\.html(?:[?#]|$)/i.test(x.href)).slice(0, 20)
    },
    body_text: clean(document.body?.innerText).slice(0, 10000)
  };
}
"""

DETAIL_JS = r"""
() => {
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const parsePrice = s => {
    if (s == null) return null;
    const n = Number(String(s).replace(/[^\d,.-]/g, '').replace(/\./g, '').replace(',', '.'));
    return Number.isFinite(n) && n > 0 ? n : null;
  };
  let title = clean(document.querySelector('h1')?.innerText || '');
  let image = document.querySelector('meta[property="og:image"]')?.content ||
              document.querySelector('img[itemprop="image"]')?.src ||
              document.querySelector('main img, .product-detail img')?.src || null;
  try { image = image ? new URL(image, location.href).href : null; } catch (_) { image = null; }
  let current = null, old = null, discount = null;
  const jsonNodes = Array.from(document.querySelectorAll('script[type="application/ld+json"]'));
  const visit = obj => {
    if (!obj || typeof obj !== 'object') return;
    if (Array.isArray(obj)) { obj.forEach(visit); return; }
    if (obj.offers) {
      const offers = Array.isArray(obj.offers) ? obj.offers : [obj.offers];
      for (const offer of offers) current = current || parsePrice(offer.price || offer.lowPrice);
    }
    if (obj.price) current = current || parsePrice(obj.price);
    for (const value of Object.values(obj)) if (value && typeof value === 'object') visit(value);
  };
  for (const node of jsonNodes) { try { visit(JSON.parse(node.textContent)); } catch (_) {} }

  const priceSelectors = [
    '[itemprop="price"]','meta[property="product:price:amount"]',
    '.price--content','.product--price','.price-unit','.price'
  ];
  for (const selector of priceSelectors) {
    const el = document.querySelector(selector);
    if (!el) continue;
    current = current || parsePrice(el.getAttribute('content') || el.innerText || el.textContent);
    if (current) break;
  }
  const body = clean(document.body?.innerText);
  const prices = [];
  const re = /(\d{1,5}(?:[.,]\d{3})*[.,]\d{2})\s*€/g;
  let match;
  while ((match = re.exec(body)) !== null) {
    const n = Number(match[1].replace(/\./g, '').replace(',', '.'));
    if (Number.isFinite(n) && n > 0 && !prices.includes(n)) prices.push(n);
  }
  const oldSelectors = ['del','s','.price--discount-old','.price--old','.list-price','[class*="crossed"]'];
  for (const selector of oldSelectors) {
    const el = document.querySelector(selector);
    if (!el) continue;
    old = parsePrice(el.innerText || el.textContent);
    if (old) break;
  }
  if (!current && prices.length) current = prices[0];
  if (!old && prices.length > 1) old = prices[1];
  const d = body.match(/[-−–]\s*(\d{1,3}(?:[.,]\d+)?)\s*%/);
  if (d) discount = Number(d[1].replace(',', '.'));
  if (!discount && current && old && old > current) discount = (1 - current / old) * 100;
  return {title, image, current_price: current, old_price: old, discount, body_text: body.slice(0, 1800)};
}
"""

def log(message):
    print(message, flush=True)

def now():
    return datetime.now(timezone.utc).isoformat()

def normalize_url(url):
    p = urlsplit(url)
    if p.hostname not in ("corso.de", "www.corso.de") or p.scheme not in ("http", "https"):
        return None
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k.lower() not in ("utm_source", "utm_medium", "utm_campaign", "gclid", "fbclid")]
    path = p.path.rstrip("/") or "/"
    first = path.strip("/").split("/", 1)[0].lower()
    if first in EXCLUDED or first in ("brands", "brand", "catalog"):
        return None
    if any(k.lower() in ("brand", "manufacturer") for k, _ in query):
        return None
    return urlunsplit(("https", "corso.de", path, urlencode(query), ""))

def _visible_input(page, kind):
    """Return a visible, enabled login input; ignore hidden duplicate Magento fields."""
    inputs = page.locator("form#login-form input, form[action*='customer/account/login'] input, input")
    candidates = []
    for index in range(inputs.count()):
        item = inputs.nth(index)
        try:
            if not item.is_visible() or not item.is_enabled():
                continue
            input_type = (item.get_attribute("type") or "text").lower()
            name = (item.get_attribute("name") or "").lower()
            element_id = (item.get_attribute("id") or "").lower()
            autocomplete = (item.get_attribute("autocomplete") or "").lower()
            if kind == "email":
                score = 0
                if input_type == "email": score += 5
                if "email" in name or "email" in element_id: score += 5
                if "username" in name or "username" in element_id: score += 3
                if autocomplete == "username": score += 4
                if input_type in ("text", "email") and score:
                    candidates.append((score, item))
            else:
                if input_type == "password":
                    candidates.append((10, item))
        except Exception:
            continue
    if not candidates:
        return None
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    return candidates[0][1]


def login(page, email, password):
    # CORSO uses a Magento-style customer account login route. Some themes render
    # hidden desktop/mobile duplicate inputs, so never select an unfiltered .first.
    page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=TIMEOUT)
    try:
        page.wait_for_load_state("networkidle", timeout=5000)
    except Exception:
        pass

    deadline = time.time() + 20
    email_input = password_input = None
    while time.time() < deadline:
        email_input = _visible_input(page, "email")
        password_input = _visible_input(page, "password")
        if email_input is not None and password_input is not None:
            break
        page.wait_for_timeout(500)

    if email_input is None or password_input is None:
        raise RuntimeError(
            "Страница входа CORSO открылась, но не удалось найти видимые поля "
            "E-Mail и Passwort в форме авторизации. "
            f"Текущий адрес: {page.url}"
        )

    email_input.fill(email)
    password_input.fill(password)

    # Submit the form containing the selected visible password field.
    form = password_input.locator("xpath=ancestor::form[1]")
    submit = form.locator(
        'button[type="submit"]:visible, input[type="submit"]:visible, '
        '#send2:visible, button.action.login:visible'
    )
    if submit.count():
        submit.first.click()
    else:
        password_input.press("Enter")

    try:
        page.wait_for_load_state("domcontentloaded", timeout=15000)
    except Exception:
        pass
    try:
        page.wait_for_timeout(1500)
    except Exception:
        pass

    # Check visible Magento validation messages without exposing credentials.
    body = page.locator("body").inner_text(timeout=5000).lower()
    if any(x in body for x in (
        "ungültig", "falsch", "nicht korrekt", "fehlgeschlagen",
        "konto ist gesperrt", "account is locked", "bitte geben sie"
    )):
        raise RuntimeError(
            "CORSO не принял данные входа или показал сообщение об ошибке. "
            "Проверьте CORSO_EMAIL и CORSO_PASSWORD в GitHub Secrets."
        )

    # Confirm the account transition, not merely disappearance of a hidden input.
    current_url = page.url.lower()
    logged_in_marker = page.locator(
        'a[href*="customer/account/logout"]:visible, '
        '.customer-name:visible, .account-nav .logged-in:visible, '
        '[data-role="customer-menu"] a[href*="logout"]:visible'
    ).count() > 0
    login_form_visible = page.locator("form#login-form:visible").count() > 0
    password_visible = page.locator(
        'form#login-form input[type="password"]:visible, '
        'form[action*="customer/account/login"] input[type="password"]:visible'
    ).count() > 0

    # A redirect away from the login URL is NOT proof of authentication:
    # nginx can return an error page and the old code treated that as success.
    if not logged_in_marker or login_form_visible or password_visible:
        title = page.title()
        body_preview = page.locator("body").inner_text(timeout=5000)[:350]
        raise RuntimeError(
            "Не удалось подтвердить авторизацию CORSO: не найден видимый признак "
            "вошедшего клиента (ссылка logout/меню аккаунта), либо осталась форма входа. "
            f"URL={page.url!r}; title={title!r}; page={body_preview!r}. "
            "Пароль и cookies не выводятся."
        )

    print("CORSO login confirmed by visible customer-account marker (credentials hidden).")

def collect_page(page, url):
    response = page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT)
    if response and response.status >= 400:
        title = page.title()
        body = page.locator("body").inner_text(timeout=3000)[:500]
        raise RuntimeError(
            f"HTTP {response.status} при открытии {url}; "
            f"title={title!r}; body={body!r}"
        )
    try:
        page.wait_for_function(
            "() => document.querySelector('a[href*=\".html\"], [class*=\"product\"], [itemprop=\"price\"]') || (document.body?.innerText || '').length > 150",
            timeout=WAIT
        )
    except Exception:
        pass
    return page.evaluate(EXTRACT_JS)

def main():
    email = os.environ.get("CORSO_EMAIL", "").strip()
    password = os.environ.get("CORSO_PASSWORD", "")
    if not email or not password:
        raise RuntimeError("Не заданы CORSO_EMAIL и CORSO_PASSWORD в GitHub Secrets.")
    previous = {}
    try:
        previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
    except Exception:
        pass

    warnings = []
    found = {}
    categories = []
    checked = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            locale="de-DE", timezone_id="Europe/Berlin",
            viewport={"width": 1440, "height": 1000},
            # Use Chromium's native Windows user agent; do not advertise Linux from a Windows runner.
        )
        page = context.new_page()
        page.set_default_timeout(8000)
        page.set_default_navigation_timeout(TIMEOUT)
        deadline = time.monotonic() + MAX_RUNTIME_SECONDS
        log(f"CORSO: collector started; hard time limit {MAX_RUNTIME_SECONDS // 60} min; navigation timeout {TIMEOUT // 1000}s")
        try:
            login(page, email, password)
            log("CORSO login: successful (credentials hidden)")
            # Do not make the public homepage a single point of failure:
            # CORSO may return HTTP 403 for "/" even after a valid customer login.
            # Start from the authenticated account page and continue with known
            # catalogue categories even if that page is blocked.
            category_urls = {normalize_url(ROOT + x) for x in SEED_CATEGORIES}
            account_page_url = ROOT + "/customer/account/index/"
            try:
                account_data = collect_page(page, account_page_url)
                for u in account_data.get("nav_links", []):
                    normalized = normalize_url(u)
                    if normalized:
                        path = urlsplit(normalized).path.lower()
                        first = path.split("/")[1] if len(path.split("/")) > 1 else ""
                        if first not in EXCLUDED and path not in ("/",):
                            category_urls.add(normalized)
            except Exception as exc:
                warnings.append(f"account page: {str(exc)[:220]}")
                print(f"CORSO account page unavailable; continuing with seed categories: {str(exc)[:160]}")
            category_candidates = sorted(x for x in category_urls if x and not urlsplit(x).path.lower().startswith(("/brands", "/catalog", "/customer")))
            if len(category_candidates) > MAX_INITIAL_CATEGORIES:
                warnings.append(f"Category discovery limit reached: {len(category_candidates)} discovered, scanning first {MAX_INITIAL_CATEGORIES}")
            category_urls = category_candidates[:MAX_INITIAL_CATEGORIES]
            product_urls = set()
            log(f"CORSO: {len(category_urls)} category URLs queued (limit {MAX_CATEGORIES})")
            for category_index, category_url in enumerate(category_urls, 1):
                if time.monotonic() >= deadline:
                    warnings.append("Global time limit reached during category scan")
                    log("CORSO: global time limit reached; stopping category scan")
                    break
                log(f"CORSO: category {category_index}/{len(category_urls)}: {category_url}")
                try:
                    data = collect_page(page, category_url)
                    categories.append({"url": category_url, "title": data.get("title"), "product_links": len(data.get("product_links", []))})
                    log(f"CORSO: category OK; product links={len(data.get('product_links', []))}; productish elements={data.get('diagnostics', {}).get('productish_element_count', 0)}; anchors={data.get('diagnostics', {}).get('anchor_count', 0)}")
                    if not data.get("product_links") and category_index <= 3:
                        diag = data.get("diagnostics", {})
                        log("CORSO DIAGNOSTICS: card selector counts=" + json.dumps(diag.get("card_selector_counts", {}), ensure_ascii=False))
                        log("CORSO DIAGNOSTICS: sample .html links=" + json.dumps(diag.get("html_anchor_samples", []), ensure_ascii=False)[:3500])
                    for item in data.get("products", []):
                        url = normalize_url(item.get("url", ""))
                        if url and PRODUCT_PATH_RE.match(urlsplit(url).path):
                            product_urls.add(url)
                    for url in data.get("product_links", []):
                        normalized = normalize_url(url)
                        if normalized and PRODUCT_PATH_RE.match(urlsplit(normalized).path):
                            product_urls.add(normalized)
                    # Queue only actual next-page links, not brand/category links.
                    for url in data.get("pagination_links", []):
                        normalized = normalize_url(url)
                        if normalized and normalized not in category_urls and len(category_urls) < MAX_CATEGORIES:
                            category_urls.append(normalized)
                except Exception as exc:
                    error_text = str(exc)
                    warnings.append(f"{category_url}: {error_text[:220]}")
                    # A site-wide 403 from nginx is not a missing category.
                    # Stop this pass instead of sending the same blocked request
                    # to dozens of other category URLs.
                    if "HTTP 403" in error_text:
                        log("CORSO category access is blocked (HTTP 403). Stopping immediately; saved catalogue will not be replaced.")
                        break
            if len(product_urls) > MAX_PRODUCTS_TO_VISIT:
                warnings.append(f"Product discovery limit reached: {len(product_urls)} discovered, scanning first {MAX_PRODUCTS_TO_VISIT}")
            product_urls = sorted(product_urls)[:MAX_PRODUCTS_TO_VISIT]
            log(f"CORSO: {len(categories)} category pages scanned; {len(product_urls)} product URLs discovered")
            for index, url in enumerate(product_urls, 1):
                if time.monotonic() >= deadline:
                    warnings.append("Global time limit reached during product scan")
                    log("CORSO: global time limit reached; stopping product scan")
                    break
                if index == 1 or index % 10 == 0:
                    log(f"CORSO: product {index}/{len(product_urls)}: {url}")
                try:
                    response = page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT)
                    if response and response.status == 403:
                        warnings.append(f"{url}: HTTP 403")
                        log("CORSO product access returned HTTP 403; stopping immediately.")
                        break
                    if response and response.status >= 400:
                        warnings.append(f"{url}: HTTP {response.status}")
                        continue
                    try:
                        page.wait_for_function("() => !!document.querySelector('h1') || (document.body?.innerText || '').length > 100", timeout=WAIT)
                    except Exception:
                        pass
                    if not PRODUCT_PATH_RE.match(urlsplit(url).path):
                        warnings.append(f"{url}: rejected non-product URL")
                        continue
                    detail = page.evaluate(DETAIL_JS)
                    current, old = detail.get("current_price"), detail.get("old_price")
                    title, image = (detail.get("title") or "").strip(), detail.get("image")
                    discount = round((1 - current / old) * 100, 1) if current and old and old > current else None
                    if current and old and discount is not None and discount >= MIN_DISCOUNT and len(title) >= 4 and image and image.startswith(("https://", "http://")):
                        found[url] = {
                            "title": title,
                            "url": url, "image": image,
                            "current_price": round(current, 2),
                            "old_price": round(old, 2) if old else None,
                            "discount": round(discount, 1),
                            "category": next((c["title"] for c in categories if urlsplit(c["url"]).path in urlsplit(url).path), "CORSO"),
                            "checked_at": now()
                        }
                    checked += 1
                    if index % 50 == 0:
                        log(f"CORSO detail pages checked: {index}/{len(product_urls)}; 50%+ deals: {len(found)}")
                except Exception as exc:
                    warnings.append(f"{url}: {str(exc)[:180]}")
                if index % 20 == 0:
                    time.sleep(0.15)
        finally:
            context.close()
            browser.close()

    products = sorted(found.values(), key=lambda x: (-x["discount"], x["title"].casefold()))
    # Never publish an incomplete pass: preserve the existing catalogue on any warning,
    # early stop, category failure, or product page that could not be checked.
    if warnings or checked < len(product_urls) or len(categories) < len(category_urls):
        log("CORSO: scan incomplete; existing catalogue will not be overwritten.")
        for warning in warnings[:30]:
            log(f"  - {warning}")
        raise RuntimeError(
            f"CORSO scan incomplete (categories {len(categories)}/{len(category_urls)}, "
            f"products {checked}/{len(product_urls)}, warnings {len(warnings)}); "
            "existing catalogue was not overwritten."
        )
    # Do not replace a previously useful catalogue with an empty result.
    if not products:
        log("CORSO DIAGNOSTICS — category scan failures:")
        for warning in warnings[:30]:
            log(f"  - {warning}")
        if not warnings:
            log("  - No page errors were recorded; check product-card selectors and account price visibility.")
        log(f"CORSO DIAGNOSTICS — categories discovered: {len(category_urls)}; category pages scanned: {len(categories)}; product URLs: {len(product_urls)}; product details checked: {checked}")
        raise RuntimeError("CORSO login worked, but no verified products with 50%+ discount and readable prices were found; existing catalogue was not overwritten. See CORSO DIAGNOSTICS above.")
    result = {
        "store": "CORSO", "source": ROOT, "minimum_discount": MIN_DISCOUNT,
        "collection_status": "complete" if not warnings else "partial",
        "collection_message": f"Проверено страниц товаров: {checked}. Найдено товаров со скидкой 50%+: {len(products)}.",
        "checked_at": now(), "categories_discovered": len(category_urls),
        "categories_scanned": len(categories), "product_pages_scanned": checked,
        "products_count": len(products), "warnings": warnings[:100],
        "categories": categories, "products": products
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log("CORSO COLLECTION SUMMARY")
    log(json.dumps({k: result[k] for k in ("collection_status","collection_message","categories_discovered","categories_scanned","product_pages_scanned","products_count","warnings")}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
