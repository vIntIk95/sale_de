#!/usr/bin/env python3
"""Collect SportSpar listings from category navigation and keep live discounts >= 50%."""
from __future__ import annotations
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit
from playwright.sync_api import sync_playwright

ROOT = "https://www.sportspar.de"
OUT = Path("sportspar/sportspar-products.json")
MIN_DISCOUNT = 50.0
MAX_CATEGORIES = 350
MAX_LISTING_PAGES = 1400
TIMEOUT = 45000
SEEDS = [
    "/aktionen", "/deal", "/topseller", "/mode-sportswear",
    "/weitere-sportarten", "/mode-sportswear/herrenbekleidung",
    "/mode-sportswear/herrenbekleidung/unterwaesche",
    "/mode-sportswear/damenbekleidung", "/mode-sportswear/kinderbekleidung",
    "/mode-sportswear/accessoires", "/marken/replay", "/marken/adidas",
]
EXCLUDED = {
    "account","checkout","search","note","wishlist","register","login","newsletter",
    "kontakt","kontaktformular","datenschutz","impressum","agb","widerruf","versand",
    "zahlung","service","faq","blog","jobs-und-stellenangebote","ueber-uns","presse",
    "cart","warenkorb","widgets","bundles","detail","media",
}
PAGE_RE = re.compile(r"\b(\d{1,4})\s+von\s+(\d{1,4})\b", re.I)
PRICE_RE = re.compile(r"(?<!\d)(\d{1,5}[.,]\d{2})(?!\d)")
DISCOUNT_RE = re.compile(r"[-−–]\s*(\d{1,3}(?:[.,]\d+)?)\s*%")

CARD_SCRIPT = r"""
() => {
  const discountRe = /[-−–]\s*(\d{1,3}(?:[.,]\d+)?)\s*%/;
  const priceRe = /\d{1,5}[.,]\d{2}/;
  const excluded = new Set([
    'account','checkout','search','note','wishlist','register','login','newsletter',
    'kontakt','kontaktformular','datenschutz','impressum','agb','widerruf','versand',
    'zahlung','service','faq','blog','jobs-und-stellenangebote','ueber-uns','presse',
    'cart','warenkorb','widgets','bundles','detail','media'
  ]);
  const cleanProductLink = (href) => {
    try {
      const u = new URL(href, location.href);
      if (!['sportspar.de','www.sportspar.de'].includes(u.hostname)) return null;
      const parts = u.pathname.split('/').filter(Boolean);
      if (parts.length !== 1 || excluded.has(parts[0].toLowerCase())) return null;
      return u.origin + u.pathname.replace(/\/+$/, '');
    } catch (_) { return null; }
  };
  const found = new Map();
  const add = (card, anchor) => {
    const raw = (card.innerText || card.textContent || '').replace(/\s+/g, ' ').trim();
    if (!raw || !priceRe.test(raw)) return;
    const match = raw.match(discountRe);
    if (!match) return;
    const url = cleanProductLink(anchor.href);
    if (!url) return;
    const links = Array.from(card.querySelectorAll('a[href]')).filter(a => cleanProductLink(a.href) === url);
    const title = links.map(a => (a.innerText || a.getAttribute('title') || '').replace(/\s+/g, ' ').trim())
      .sort((a,b) => b.length-a.length)[0] || anchor.getAttribute('title') || (anchor.innerText || '').trim();
    if (!title || title.length < 4) return;
    const img = card.querySelector('img');
    let image = img ? (img.getAttribute('data-src') || img.getAttribute('data-lazy-src') ||
      img.getAttribute('data-original') || img.getAttribute('src') || '') : '';
    if (!image && img && img.getAttribute('srcset')) image = img.getAttribute('srcset').split(',')[0].trim().split(/\s+/)[0];
    try { image = image ? new URL(image, location.href).href : ''; } catch (_) {}
    const record = {url,title,card_text:raw,discount_text:match[1],image};
    const old = found.get(url);
    if (!old || record.title.length > old.title.length) found.set(url, record);
  };

  const roots = Array.from(document.querySelectorAll('.product-box, .product-list-item, [data-product-information]'));
  for (const root of roots) {
    for (const a of Array.from(root.querySelectorAll('a[href]'))) add(root,a);
  }
  if (found.size === 0) {
    for (const a of Array.from(document.querySelectorAll('a[href]'))) {
      if (!cleanProductLink(a.href)) continue;
      let node = a.parentElement;
      for (let depth=0; node && depth<9; depth++,node=node.parentElement) {
        const txt = (node.innerText || '').replace(/\s+/g,' ').trim();
        if (txt.length > 1400) continue;
        if (discountRe.test(txt) && priceRe.test(txt)) { add(node,a); break; }
      }
    }
  }
  return {
    card_count: roots.length,
    products: Array.from(found.values()),
    h1: (document.querySelector('h1')?.innerText || document.title || '').trim(),
    page_url: location.href,
    title: document.title
  };
}
"""

def now():
    return datetime.now(timezone.utc).isoformat()

def number(value):
    try:
        return float(value.replace(".", "").replace(",", ".")) if "," in value else float(value)
    except Exception:
        return None

def prices(text):
    matches = list(PRICE_RE.finditer(text))
    vals = [number(m.group(1)) for m in matches]
    vals = [v for v in vals if v is not None]
    if not vals:
        return None, None
    current = vals[0]
    old = None
    statt = re.search(r"\bstatt\b", text, re.I)
    if statt:
        match = PRICE_RE.search(text, statt.end())
        if match:
            old = number(match.group(1))
    if old is None and len(vals) > 1:
        old = vals[1]
    return current, old

def page_url(base, n):
    p = urlsplit(base)
    q = parse_qs(p.query, keep_blank_values=True)
    q["p"] = [str(n)]
    return urlunsplit((p.scheme,p.netloc,p.path,urlencode(q,doseq=True),""))

def page_info(page):
    txt = page.locator("body").inner_text(timeout=7000)
    m = PAGE_RE.search(re.sub(r"\s+"," ",txt))
    return (int(m.group(1)),int(m.group(2)),txt) if m else (None,None,txt)

def candidates(page):
    page.goto(ROOT + "/", wait_until="domcontentloaded", timeout=TIMEOUT)
    page.wait_for_timeout(400)
    links = page.locator("a[href]").evaluate_all("""els => els.map(a => ({
      href:a.href, nav:!!a.closest('nav,header,.navigation-main,.main-navigation,.main-navigation-menu')
    }))""")
    out = {ROOT + path for path in SEEDS}
    for item in links:
        try:
            p = urlsplit(item["href"])
            if p.hostname not in ("sportspar.de","www.sportspar.de"):
                continue
            seg = [x for x in p.path.split("/") if x]
            if not seg or len(seg)>5 or seg[0].lower() in EXCLUDED:
                continue
            if len(seg)>=2 or item["nav"]:
                out.add(ROOT + "/" + "/".join(seg))
        except Exception:
            pass
    result = sorted(out)
    if len(result)>MAX_CATEGORIES:
        seeds = {ROOT+x for x in SEEDS}
        others = [x for x in result if x not in seeds]
        others.sort(key=lambda x:(x.count("/"),len(x)),reverse=True)
        result = sorted(seeds) + others[:MAX_CATEGORIES-len(seeds)]
    return result

def navigate(page,url):
    last = None
    for attempt in range(2):
        try:
            response = page.goto(url,wait_until="domcontentloaded",timeout=TIMEOUT)
            page.wait_for_timeout(350)
            if response is None:
                return
            if response.status >= 400:
                raise RuntimeError("HTTP " + str(response.status))
            title = page.title()
            body = page.locator("body").inner_text(timeout=5000)
            if "Attention Required!" in title or "Sorry, you have been blocked" in body:
                raise RuntimeError("Cloudflare/anti-bot blocked the page")
            return
        except Exception as exc:
            last = exc
            if attempt == 0:
                time.sleep(1)
    raise RuntimeError(f"{url}: {last}")

def extract(page):
    data = page.evaluate(CARD_SCRIPT)
    result=[]
    for raw in data.get("products",[]):
        m = DISCOUNT_RE.search(raw.get("discount_text",""))
        if not m:
            continue
        discount=float(m.group(1).replace(",","."))
        if discount < MIN_DISCOUNT:
            continue
        current,old=prices(raw.get("card_text",""))
        if current is None or current<=0:
            continue
        if old is not None and old<=current:
            old=None
        result.append({
            "title":raw["title"],"url":raw["url"],"image":raw.get("image") or None,
            "current_price":round(current,2),"old_price":round(old,2) if old is not None else None,
            "discount":round(discount,1),"category":data.get("h1") or "SportSpar",
            "source_category_url":data.get("page_url") or page.url,"checked_at":now()
        })
    return result,int(data.get("card_count") or 0),data.get("h1") or ""

def old_products():
    try:
        data=json.loads(OUT.read_text(encoding="utf-8"))
        return data.get("products",[]) if isinstance(data.get("products"),list) else []
    except Exception:
        return []

def merge(*groups):
    by_url={}
    for group in groups:
        for item in group:
            if item.get("url"):
                by_url[item["url"]]=item
    return sorted(by_url.values(),key=lambda x:(-float(x.get("discount") or 0),x.get("title","").casefold()))

def main():
    started=now()
    previous=old_products()
    warnings=[]
    found={}
    category_total=0
    page_total=0
    recognized=0
    complete=True
    report_categories=[]
    category_urls=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        context=browser.new_context(
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="de-DE",viewport={"width":1440,"height":1000}
        )
        page=context.new_page()
        page.route("**/*",lambda route: route.abort() if route.request.resource_type in ("image","font","media") else route.continue_())
        try:
            category_urls=candidates(page)
            print(f"SportSpar: {len(category_urls)} candidate category URLs discovered from navigation and seed pages")
            for url in category_urls:
                if page_total>=MAX_LISTING_PAGES:
                    complete=False
                    warnings.append("Reached page safety cap of "+str(MAX_LISTING_PAGES))
                    break
                try:
                    navigate(page,url)
                except Exception as exc:
                    msg=str(exc)
                    if "HTTP 404" in msg or "HTTP 410" in msg:
                        continue
                    complete=False
                    warnings.append(msg[:300])
                    print("WARNING category:",msg[:200])
                    continue

                items,cards,title=extract(page)
                current,total,_=page_info(page)
                if total is None and cards==0 and not items:
                    continue
                recognized+=1
                category_total+=1
                page_total+=1
                if total is None:
                    complete=False
                    warnings.append("Could not read pagination count: "+url)
                elif current not in (None,1):
                    complete=False
                    warnings.append(f"Expected page 1 but page shows {current}: {url}")
                elif cards==0 and not items:
                    complete=False
                    warnings.append("Listing recognized but card selector returned no products: "+url)
                total=total or 1
                report_categories.append({"url":url,"title":title or url,"pages":total,"deals50_page1":len(items)})
                for item in items:
                    found[item["url"]]=item
                print(f"LISTING {category_total}: {url} | pages={total} | cards={cards} | deals50+={len(items)}")

                for n in range(2,total+1):
                    if page_total>=MAX_LISTING_PAGES:
                        complete=False
                        warnings.append("Reached page safety cap of "+str(MAX_LISTING_PAGES))
                        break
                    target=page_url(url,n)
                    try:
                        navigate(page,target)
                        actual,actual_total,_=page_info(page)
                        if actual is not None and actual!=n:
                            raise RuntimeError(f"Pagination mismatch: requested {n}, site shows {actual}")
                        if actual_total is not None and actual_total!=total:
                            raise RuntimeError(f"Page count changed during scan ({total} -> {actual_total})")
                        subitems,subcards,_=extract(page)
                        if subcards==0 and not subitems:
                            raise RuntimeError("Page opened but no product cards were detected")
                        for item in subitems:
                            found[item["url"]]=item
                        page_total+=1
                        print(f"  PAGE {n}/{total}: cards={subcards} deals50+={len(subitems)}")
                    except Exception as exc:
                        complete=False
                        warnings.append(f"{target}: {str(exc)[:220]}")
                        print(f"WARNING page: {target} | {str(exc)[:160]}")
                        break
                time.sleep(0.1)
        finally:
            context.close()
            browser.close()

    new=list(found.values())
    if recognized==0:
        complete=False
        warnings.append("No product listing pages recognised.")
    if complete and not new:
        complete=False
        warnings.append("No 50%+ products found; previous catalogue retained.")

    if complete:
        products=merge(new)
        status="complete"
        message=f"Полный обход: {category_total} категорий, {page_total} страниц; найдено товаров со скидкой 50%+: {len(products)}."
    else:
        products=merge(previous,new)
        status="partial" if products else "blocked"
        message=f"Сбор SportSpar не завершён полностью. Новых товаров 50%+: {len(new)}. Предыдущий каталог сохранён; полнота не подтверждена."

    result={
        "store":"SportSpar","source":ROOT,"minimum_discount":MIN_DISCOUNT,
        "collection_status":status,"collection_message":message,
        "checked_at":now(),"scan_started_at":started,
        "categories_discovered":len(category_urls),"categories_scanned":category_total,
        "listing_pages_scanned":page_total,"recognized_listings":recognized,
        "products_found_this_scan":len(new),"products_count":len(products),
        "warnings":warnings[:100],"categories":report_categories,"products":products
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SPORTSPAR COLLECTION SUMMARY")
    print(json.dumps({k:result[k] for k in (
        "collection_status","collection_message","categories_discovered","categories_scanned",
        "listing_pages_scanned","recognized_listings","products_found_this_scan","products_count","warnings"
    )},ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
