#!/usr/bin/env python3
"""Collect CORSO products visible to the authenticated customer account.

Credentials are read only from CORSO_EMAIL and CORSO_PASSWORD environment variables.
The script never prints credentials or saves browser cookies.
"""
from __future__ import annotations

import json
import os
import html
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
MAX_CATEGORIES = 120
MAX_PRODUCTS_TO_VISIT = 2500
TIMEOUT = 30000
WAIT = 7000

SEED_CATEGORIES = [
    "/aktionen.html", "/neu.html", "/damen.html", "/neu/neue-herrenmode.html",
    "/kinder/schuhe.html", "/brands",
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
      if (['account','login','logout','register','registrierung','warenkorb','cart','checkout','kontakt','impressum','datenschutz','agb','widerruf','versand','zahlung','hilfe','newsletter','search'].includes(first)) return null;
      return u.origin + u.pathname.replace(/\/+$/, '') + (u.search || '');
    } catch (_) { return null; }
  }

  const cardSelectors = [
    '[class*="product-box"]','[class*="product-item"]','[class*="product-card"]',
    '.product--box','.product-box','.product-list-item','article'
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
      .filter(x => x.url);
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
    .map(a => sameHostUrl(a.href)).filter(Boolean);
  const navLinks = Array.from(document.querySelectorAll('nav a[href], header a[href], .navigation a[href], .main-navigation a[href]'))
    .map(a => sameHostUrl(a.href)).filter(Boolean);

  const ld = [];
  for (const node of document.querySelectorAll('script[type="application/ld+json"]')) {
    try { ld.push(JSON.parse(node.textContent)); } catch (_) {}
  }
  return {
    url: location.href,
    title: clean(document.querySelector('h1')?.innerText || document.title),
    products, product_links: Array.from(new Set(productLinks)),
    nav_links: Array.from(new Set(navLinks)), json_ld: ld,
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
  let title = clean(document.querySelector('h1')?.innerText || document.title);
  let image = document.querySelector('meta[property="og:image"]')?.content ||
              document.querySelector('img[itemprop="image"]')?.src ||
              document.querySelector('main img, .product-detail img')?.src || null;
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

def now():
    return datetime.now(timezone.utc).isoformat()

def normalize_url(url):
    p = urlsplit(url)
    if p.hostname not in ("corso.de", "www.corso.de") or p.scheme not in ("http", "https"):
        return None
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k.lower() not in ("utm_source", "utm_medium", "utm_campaign", "gclid", "fbclid")]
    return urlunsplit(("https", "corso.de", p.path.rstrip("/"), urlencode(query), ""))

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
        'a[href*="customer/account/logout"]:visible, '
        '.customer-name:visible, .account-nav .logged-in:visible'
    ).count() > 0
    login_form_visible = page.locator("form#login-form:visible").count() > 0
    password_visible = page.locator(
        'form#login-form input[type="password"]:visible, '
        'form[action*="customer/account/login"] input[type="password"]:visible'
    ).count() > 0
    account_url = "customer/account/index" in current_url

    if not (logged_in_marker or account_url) and (login_form_visible or password_visible):
        raise RuntimeError(
            "Форма входа CORSO осталась открыта после отправки. "
            "Проверьте правильность CORSO_EMAIL/CORSO_PASSWORD; "
            "если данные верны, сайт может требовать CAPTCHA или подтверждение."
        )

    print("CORSO login submitted; account transition detected (credentials hidden).")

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


def discover_sitemap_urls(page):
    """Read publicly exposed CORSO sitemaps; do not bypass access controls."""
    candidates = []
    try:
        response = page.request.get(ROOT + "/robots.txt", timeout=10000)
        if response.ok:
            candidates.extend(re.findall(r"(?im)^\s*Sitemap:\s*(https?://\S+)", response.text()))
    except Exception as exc:
        print(f"CORSO sitemap: robots.txt unavailable ({type(exc).__name__})")
    candidates.extend([ROOT + "/sitemap.xml", ROOT + "/sitemap_index.xml", ROOT + "/sitemap-index.xml"])
    queue = list(dict.fromkeys(candidates))
    visited, discovered = set(), set()
    while queue and len(visited) < 12:
        sitemap_url = queue.pop(0)
        if sitemap_url in visited:
            continue
        visited.add(sitemap_url)
        try:
            response = page.request.get(sitemap_url, timeout=15000)
            if not response.ok:
                continue
            locs = re.findall(r"<loc>\s*(.*?)\s*</loc>", response.text(), flags=re.I | re.S)
            for raw in locs:
                url = html.unescape(raw.strip())
                if not url.startswith(("https://corso.de/", "https://www.corso.de/")):
                    continue
                if re.search(r"\.xml(?:\.gz)?(?:$|\?)", url, flags=re.I):
                    queue.append(url)
                else:
                    normalized = normalize_url(url)
                    if normalized:
                        discovered.add(normalized)
        except Exception as exc:
            print(f"CORSO sitemap unavailable: {sitemap_url} ({type(exc).__name__})")
    print(f"CORSO sitemap: {len(discovered)} public page URLs discovered")
    return discovered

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
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.set_default_timeout(10000)
        try:
            login(page, email, password)
            print("CORSO login: successful (credentials hidden)")
            sitemap_urls = discover_sitemap_urls(page)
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
            category_urls = sorted(x for x in category_urls if x)[:MAX_CATEGORIES]
            # Sitemap URLs are public URL discovery only; inaccessible pages are skipped.
            product_urls = set(sitemap_urls)
            for category_url in category_urls:
                try:
                    data = collect_page(page, category_url)
                    categories.append({"url": category_url, "title": data.get("title"), "product_links": len(data.get("product_links", []))})
                    for item in data.get("products", []):
                        url = normalize_url(item.get("url", ""))
                        if url:
                            item["url"] = url
                            product_urls.add(url)
                            if item.get("current_price") and item.get("discount") and item["discount"] >= MIN_DISCOUNT:
                                item["checked_at"] = now()
                                item["category"] = data.get("title") or category_url
                                found[url] = item
                    for url in data.get("product_links", []):
                        normalized = normalize_url(url)
                        if normalized:
                            product_urls.add(normalized)
                except Exception as exc:
                    warnings.append(f"{category_url}: {str(exc)[:220]}")
            product_urls = sorted(product_urls)[:MAX_PRODUCTS_TO_VISIT]
            print(f"CORSO: {len(categories)} category pages, {len(product_urls)} product URLs discovered")
            for index, url in enumerate(product_urls, 1):
                try:
                    response = page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT)
                    if response and response.status >= 400:
                        warnings.append(f"{url}: HTTP {response.status}; page not accessible to this run")
                        continue
                    try:
                        page.wait_for_function("() => !!document.querySelector('h1') || (document.body?.innerText || '').length > 100", timeout=WAIT)
                    except Exception:
                        pass
                    detail = page.evaluate(DETAIL_JS)
                    current, old, discount = detail.get("current_price"), detail.get("old_price"), detail.get("discount")
                    if not discount and current and old and old > current:
                        discount = round((1 - current / old) * 100, 1)
                    if current and discount is not None and discount >= MIN_DISCOUNT:
                        found[url] = {
                            "title": detail.get("title") or urlsplit(url).path.rsplit("/", 1)[-1],
                            "url": url, "image": detail.get("image"),
                            "current_price": round(current, 2),
                            "old_price": round(old, 2) if old else None,
                            "discount": round(discount, 1),
                            "category": next((c["title"] for c in categories if urlsplit(c["url"]).path in urlsplit(url).path), "CORSO"),
                            "checked_at": now()
                        }
                    checked += 1
                    if index % 50 == 0:
                        print(f"CORSO detail pages checked: {index}/{len(product_urls)}; 50%+ deals: {len(found)}")
                except Exception as exc:
                    warnings.append(f"{url}: {str(exc)[:180]}")
                if index % 20 == 0:
                    time.sleep(0.15)
        finally:
            context.close()
            browser.close()

    products = sorted(found.values(), key=lambda x: (-x["discount"], x["title"].casefold()))
    # Do not replace a previously useful catalogue with an empty or failed login result.
    if not products:
        print("CORSO DIAGNOSTICS — no new verified 50%+ products were collected:")
        for warning in warnings[:30]:
            print(f"  - {warning}")
        if not warnings:
            print("  - No page errors were recorded; check product-card selectors and account price visibility.")
        print(f"CORSO DIAGNOSTICS — sitemap URLs: {len(sitemap_urls)}; categories discovered: {len(category_urls)}; category pages scanned: {len(categories)}; product URLs: {len(product_urls)}; product details checked: {checked}")

        previous_products = previous.get("products", []) if isinstance(previous, dict) else []
        result = dict(previous) if previous_products else {
            "store": "CORSO", "source": ROOT, "minimum_discount": MIN_DISCOUNT,
            "categories": [], "products": [], "products_count": 0
        }
        result.update({
            "collection_status": "stale" if previous_products else "partial",
            "collection_message": (
                f"Новых товаров не получено. Сохранён предыдущий каталог: {len(previous_products)} товаров."
                if previous_products else
                "Сбор не получил подтверждённые товары. Каталог не содержит проверенных предложений."
            ),
            "last_attempt_at": now(),
            "warnings": (warnings or ["No verified products with discount 50%+ were returned."])[:100],
            "sitemap_urls_discovered": len(sitemap_urls),
            "categories_discovered": len(category_urls),
            "categories_scanned": len(categories),
            "product_pages_scanned": checked,
            "products_count": len(previous_products),
        })
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("CORSO catalogue preserved; workflow can continue.")
        return
    result = {
        "store": "CORSO", "source": ROOT, "minimum_discount": MIN_DISCOUNT,
        "collection_status": "complete" if not warnings else "partial",
        "collection_message": f"Проверено страниц товаров: {checked}. Найдено товаров со скидкой 50%+: {len(products)}.",
        "checked_at": now(), "sitemap_urls_discovered": len(sitemap_urls), "categories_discovered": len(category_urls),
        "categories_scanned": len(categories), "product_pages_scanned": checked,
        "products_count": len(products), "warnings": warnings[:100],
        "categories": categories, "products": products
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("CORSO COLLECTION SUMMARY")
    print(json.dumps({k: result[k] for k in ("collection_status","collection_message","categories_discovered","categories_scanned","product_pages_scanned","products_count","warnings")}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
