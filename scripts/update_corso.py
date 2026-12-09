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
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode

from playwright.sync_api import sync_playwright

ROOT = "https://corso.de"
LOGIN_URL = ROOT + "/customer/account/login/referer/aHR0cHM6Ly9jb3Jzby5kZS9jdXN0b21lci9hY2NvdW50L2luZGV4Lw~~/"
OUTPUT = Path("corso/corso-products.json")
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SALE_RADAR_DE"
STATE_FILE = STATE_DIR / "corso-scan-state.json"
MIN_DISCOUNT = 50.0
MAX_CATEGORIES = 100
MAX_INITIAL_CATEGORIES = 100
MAX_PRODUCTS_PER_RUN = 900
PRODUCT_PATH_RE = re.compile(r"(?:^|/)c\d+-\d+-[^/]+\.html$", re.IGNORECASE)
TIMEOUT = 15000
WAIT = 1000
MAX_RUNTIME_SECONDS = 7 * 60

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
      .filter(x => x.url && /(?:^|\/)c\d+-\d+-[^/]+\.html$/i.test(new URL(x.url).pathname));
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
    .filter(u => /(?:^|\/)c\d+-\d+-[^/]+\.html$/i.test(new URL(u).pathname));
  const navLinks = Array.from(document.querySelectorAll('nav a[href], header a[href], .navigation a[href], .main-navigation a[href]'))
    .map(a => sameHostUrl(a.href)).filter(Boolean);
  const categoryLinks = Array.from(document.querySelectorAll('a[href]'))
    .map(a => sameHostUrl(a.href)).filter(Boolean)
    .filter(u => /\.html(?:\?|$)/i.test(u) && !/(?:^|\/)c\d+-\d+-[^/]+\.html$/i.test(new URL(u).pathname));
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
  // Schema.org prices commonly use a dot decimal (129.99), while visible
  // German prices use comma decimals and optional dot thousands (1.299,99 €).
  const parsePrice = value => {
    if (value == null || value === '') return null;
    if (typeof value === 'number') return Number.isFinite(value) && value > 0 ? value : null;
    let raw = String(value).replace(/[^\d,.-]/g, '');
    if (!raw) return null;
    if (raw.includes(',')) {
      raw = raw.replace(/\./g, '').replace(',', '.');
    } else if ((raw.match(/\./g) || []).length > 1) {
      raw = raw.replace(/\./g, '');
    } else if (/\.\d{3}$/.test(raw)) {
      raw = raw.replace(/\\./g, '');
    }
    const n = Number(raw);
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
    '[data-price-amount][data-price-type="finalPrice"]',
    '[data-price-amount]','.price--content','.product--price',
    '.price-unit','.special-price .price','.price'
  ];
  for (const selector of priceSelectors) {
    const el = document.querySelector(selector);
    if (!el) continue;
    current = current || parsePrice(
      el.getAttribute('content') || el.getAttribute('data-price-amount') ||
      el.innerText || el.textContent
    );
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
  const oldSelectors = [
    'del','s','[data-price-type="oldPrice"]',
    '.old-price','.old-price .price','.price--discount-old',
    '.price--old','.list-price','.rrp-price',
    '[class*="old-price"]','[class*="crossed"]','[class*="strike"]'
  ];
  for (const selector of oldSelectors) {
    const el = document.querySelector(selector);
    if (!el) continue;
    old = parsePrice(
      el.getAttribute('content') || el.getAttribute('data-price-amount') ||
      el.innerText || el.textContent
    );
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

def is_product_url(url):
    try:
        return bool(PRODUCT_PATH_RE.search(urlsplit(url).path))
    except Exception:
        return False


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

    state = {"queue": [], "cursor": 0, "products": {}, "checked_urls": [], "failed_urls": {}}
    try:
        loaded = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(loaded, dict) and isinstance(loaded.get("queue"), list):
            state.update(loaded)
    except Exception:
        pass

    warnings = []
    categories = []
    checked_this_run = 0
    price_diagnostics = 0
    product_urls = set()
    queue = list(state.get("queue", []))
    cursor = int(state.get("cursor", 0))
    checked_urls = set(state.get("checked_urls", []))
    results = dict(state.get("products", {}))
    failed_urls = dict(state.get("failed_urls", {}))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(locale="de-DE", timezone_id="Europe/Berlin",
                                      viewport={"width": 1440, "height": 1000})
        page = context.new_page()
        # Product detail pages only need HTML/JS for price extraction. Blocking
        # heavy visual resources reduces navigation time on the home Windows runner.
        def skip_heavy_resources(route):
            request = route.request
            if request.resource_type in ("image", "font", "media"):
                route.abort()
                return
            if any(host in request.url.lower() for host in (
                "google-analytics", "googletagmanager", "facebook.net",
                "hotjar", "clarity.ms", "doubleclick"
            )):
                route.abort()
                return
            route.continue_()
        page.route("**/*", skip_heavy_resources)
        page.set_default_timeout(5000)
        page.set_default_navigation_timeout(TIMEOUT)
        deadline = time.monotonic() + MAX_RUNTIME_SECONDS
        log(f"CORSO: incremental collector; limit {MAX_RUNTIME_SECONDS // 60} min / {MAX_PRODUCTS_PER_RUN} products per run")
        try:
            login(page, email, password)
            log("CORSO login: successful (credentials hidden)")
            category_urls = {normalize_url(ROOT + x) for x in SEED_CATEGORIES}
            try:
                account_data = collect_page(page, ROOT + "/customer/account/index/")
                for u in account_data.get("nav_links", []):
                    normalized = normalize_url(u)
                    if normalized and not is_product_url(normalized):
                        category_urls.add(normalized)
            except Exception as exc:
                warnings.append(f"account page: {str(exc)[:180]}")

            category_queue = sorted(
                u for u in category_urls if u and
                not urlsplit(u).path.lower().startswith(("/brands", "/catalog", "/customer")) and
                not is_product_url(u)
            )
            category_candidates = []
            seen_categories = set()
            idx = 0
            log(f"CORSO: starting category discovery from {len(category_queue)} URLs")
            while idx < len(category_queue) and len(category_candidates) < MAX_CATEGORIES:
                if time.monotonic() >= deadline:
                    warnings.append("Time limit reached during category discovery")
                    break
                category_url = category_queue[idx]
                idx += 1
                if category_url in seen_categories:
                    continue
                seen_categories.add(category_url)
                try:
                    data = collect_page(page, category_url)
                    category_candidates.append(category_url)
                    categories.append({"url": category_url, "title": data.get("title"),
                                       "product_links": len(data.get("product_links", []))})
                    for item in data.get("products", []):
                        u = normalize_url(item.get("url", ""))
                        if u and is_product_url(u):
                            product_urls.add(u)
                    for u in data.get("product_links", []):
                        u = normalize_url(u)
                        if u and is_product_url(u):
                            product_urls.add(u)
                    for u in data.get("pagination_links", []):
                        u = normalize_url(u)
                        if u and not is_product_url(u) and u not in seen_categories and u not in category_queue:
                            category_queue.append(u)
                except Exception as exc:
                    warnings.append(f"{category_url}: {str(exc)[:180]}")
                    if "HTTP 403" in str(exc):
                        log("CORSO category scan received HTTP 403; retaining progress.")
                        break
            log(f"CORSO: scanned {len(category_candidates)} category pages; discovered {len(product_urls)} product URLs")

            old_queue = [u for u in queue if is_product_url(u)]
            old_set = set(old_queue)
            queue = old_queue + sorted(u for u in product_urls if u not in old_set)
            cursor = min(cursor, len(old_queue))
            log(f"CORSO: discovered {len(product_urls)} products; queued {len(queue)}; cursor {cursor}; already checked {len(checked_urls)}")

            # Reuse the authenticated session state across a small number of
            # independent worker browsers. Playwright's sync API is not thread-safe,
            # so every worker owns its own Playwright/browser/context/page.
            auth_state = context.storage_state()
            worker_count = 3
            claim_lock = threading.Lock()
            save_lock = threading.Lock()
            next_index = [cursor]
            checked_count = [0]
            diagnostic_count = [0]
            stop_workers = [False]

            def save_checkpoint():
                STATE_DIR.mkdir(parents=True, exist_ok=True)
                STATE_FILE.write_text(json.dumps({
                    "queue": queue, "cursor": cursor, "products": results,
                    "checked_urls": sorted(checked_urls), "failed_urls": failed_urls,
                    "updated_at": now()
                }, ensure_ascii=False), encoding="utf-8")

            def worker(worker_id):
                nonlocal cursor
                with sync_playwright() as worker_playwright:
                    worker_browser = worker_playwright.chromium.launch(headless=True)
                    worker_context = worker_browser.new_context(
                        locale="de-DE", timezone_id="Europe/Berlin",
                        viewport={"width": 1440, "height": 1000},
                        storage_state=auth_state
                    )
                    worker_page = worker_context.new_page()
                    worker_page.set_default_timeout(5000)
                    worker_page.set_default_navigation_timeout(10000)

                    def worker_skip_resources(route):
                        request = route.request
                        if request.resource_type in ("image", "font", "media"):
                            route.abort()
                        elif any(host in request.url.lower() for host in (
                            "google-analytics", "googletagmanager", "facebook.net",
                            "hotjar", "clarity.ms", "doubleclick"
                        )):
                            route.abort()
                        else:
                            route.continue_()
                    worker_page.route("**/*", worker_skip_resources)

                    try:
                        while time.monotonic() < deadline:
                            with claim_lock:
                                if stop_workers[0] or checked_count[0] >= MAX_PRODUCTS_PER_RUN:
                                    break
                                while next_index[0] < len(queue) and queue[next_index[0]] in checked_urls:
                                    next_index[0] += 1
                                if next_index[0] >= len(queue):
                                    break
                                index = next_index[0]
                                next_index[0] += 1
                                url = queue[index]
                            try:
                                response = worker_page.goto(
                                    url, wait_until="domcontentloaded", timeout=10000
                                )
                                if response and response.status == 404:
                                    with claim_lock:
                                        warnings.append(f"{url}: HTTP 404; skipped")
                                        checked_urls.add(url)
                                        failed_urls.pop(url, None)
                                        checked_count[0] += 1
                                    continue
                                if response and response.status >= 400:
                                    with claim_lock:
                                        failed_urls[url] = f"HTTP {response.status}"
                                        warnings.append(f"{url}: HTTP {response.status}; retry next run")
                                        if response.status in (403, 429):
                                            stop_workers[0] = True
                                    continue
                                try:
                                    worker_page.wait_for_selector("h1", state="attached", timeout=1500)
                                except Exception:
                                    pass
                                detail = worker_page.evaluate(DETAIL_JS)
                                current, old = detail.get("current_price"), detail.get("old_price")
                                title = (detail.get("title") or "").strip()
                                image = detail.get("image")
                                discount = round((1 - current / old) * 100, 1) if current and old and old > current else None

                                with claim_lock:
                                    if diagnostic_count[0] < 5:
                                        log("CORSO PRICE SAMPLE: " + json.dumps({
                                            "title_found": bool(title), "current_price": current,
                                            "old_price": old, "discount_percent": discount,
                                            "image_found": bool(image)
                                        }, ensure_ascii=False))
                                        diagnostic_count[0] += 1
                                    if (current and old and discount is not None and
                                        discount >= MIN_DISCOUNT and len(title) >= 4 and image and
                                        image.startswith(("https://", "http://"))):
                                        results[url] = {
                                            "title": title, "url": url, "image": image,
                                            "current_price": round(current, 2),
                                            "old_price": round(old, 2),
                                            "discount": round(discount, 1),
                                            "category": "CORSO", "checked_at": now()
                                        }
                                    else:
                                        results.pop(url, None)
                                    checked_urls.add(url)
                                    failed_urls.pop(url, None)
                                    checked_count[0] += 1
                                    while cursor < len(queue) and queue[cursor] in checked_urls:
                                        cursor += 1
                                    if checked_count[0] % 10 == 0:
                                        log(
                                            f"CORSO: checked this run {checked_count[0]}; "
                                            f"total {len(checked_urls)}/{len(queue)}; "
                                            f"deals 50%+: {len(results)}"
                                        )
                                        save_checkpoint()
                            except Exception as exc:
                                with claim_lock:
                                    failed_urls[url] = str(exc)[:180]
                                    warnings.append(f"{url}: {str(exc)[:180]}; retry next run")
                    finally:
                        worker_context.close()
                        worker_browser.close()

            log(f"CORSO: checking product pages with {worker_count} parallel workers")
            with ThreadPoolExecutor(max_workers=worker_count) as pool:
                futures = [pool.submit(worker, worker_id) for worker_id in range(worker_count)]
                for future in futures:
                    future.result()
            checked_this_run = checked_count[0]
            while cursor < len(queue) and queue[cursor] in checked_urls:
                cursor += 1
            save_checkpoint()

        finally:
            context.close()
            browser.close()

    complete = cursor >= len(queue)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps({
        "queue": queue, "cursor": cursor, "products": results,
        "checked_urls": sorted(checked_urls), "failed_urls": failed_urls,
        "updated_at": now()
    }, ensure_ascii=False), encoding="utf-8")

    deals = sorted(results.values(), key=lambda x: (-x["discount"], x["title"].casefold()))
    if deals or not previous.get("products"):
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps({
            "store": "CORSO", "source": ROOT, "minimum_discount": MIN_DISCOUNT,
            "collection_status": "complete" if complete else "partial",
            "collection_message": f"Проверено {len(checked_urls)} из {len(queue)} товаров; найдено скидок 50%+: {len(deals)}. " +
                                  ("Обход завершён." if complete else "Проверка продолжится при следующем запуске."),
            "checked_at": now(), "categories_discovered": len(category_candidates) if 'category_candidates' in locals() else 0,
            "categories_scanned": len(categories), "product_pages_scanned": len(checked_urls),
            "products_count": len(deals), "warnings": warnings[:100],
            "categories": categories, "products": deals
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    log("CORSO INCREMENTAL SUMMARY")
    log(json.dumps({"status": "complete" if complete else "partial",
                    "checked_this_run": checked_this_run, "checked_total": len(checked_urls),
                    "queue_total": len(queue), "remaining": max(0, len(queue) - cursor),
                    "products_50_plus": len(deals), "retry_pending": len(failed_urls),
                    "checkpoint": str(STATE_FILE)}, ensure_ascii=False, indent=2))
    for warning in warnings[:20]:
        log("CORSO WARNING: " + warning)

if __name__ == "__main__":
    main()
