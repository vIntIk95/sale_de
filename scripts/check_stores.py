#!/usr/bin/env python3
"""Check public store pages without treating bot protection as an outage."""

import json
import socket
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

STORES = {
    "SportSpar": "https://www.sportspar.de/aktionen",
    "CORSO": "https://corso.de/aktionen.html",
    "H&M Germany": "https://www2.hm.com/de_de/sale.html",
    "adidas Germany": "https://www.adidas.de/letzte_groessen-outlet",
    "Outlet46": "https://www.outlet46.de/",
    "Zara Germany": "https://www.zara.com/de/",
    "Lidl Germany": "https://www.lidl.de/",
    "Zalando Lounge Germany": "https://www.zalando-lounge.de/",
    "MediaMarkt Germany": "https://www.mediamarkt.de/",
    "Saturn Germany": "https://www.saturn.de/",
    "notebooksbilliger.de": "https://www.notebooksbilliger.de/",
    "Cyberport Germany": "https://www.cyberport.de/",
    "ALTERNATE Germany": "https://www.alternate.de/",
}

USER_AGENT = "SaleCatalogMonitor/2.0 (+https://vintik95.github.io/sale_de/)"
TIMEOUT_SECONDS = 18
MAX_ATTEMPTS = 2


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def classify_http(code):
    if 200 <= code < 400:
        return "online"
    if code in (401, 403, 407, 429):
        return "blocked"
    if code in (404, 410):
        return "manual_check"
    if 500 <= code <= 599:
        return "server_error"
    return "http_error"


def message_for(status, code=None, reason=None):
    if status == "online":
        return f"Страница отвечает (HTTP {code})."
    if status == "blocked":
        return (
            f"HTTP {code}: сервер ограничил автоматический запрос из GitHub Actions. "
            "Это не доказывает, что сайт недоступен покупателям; проверьте ссылку вручную."
        )
    if status == "manual_check":
        return (
            f"GitHub Actions получил HTTP {code}. Проверьте ссылку в обычном браузере: "
            "защита от автоматических запросов может возвращать служебный ответ."
        )
    if status == "server_error":
        return (
            f"Сервер магазина вернул HTTP {code}. Это может быть временная ошибка; "
            "повторная проверка запланирована по расписанию."
        )
    if status == "timeout":
        return (
            "Сайт не ответил в отведённое время. Это временный результат проверки, "
            "а не подтверждение, что магазин выключен."
        )
    if status == "network_error":
        return f"Сетевая ошибка при проверке из GitHub Actions: {reason or 'причина не указана'}."
    return f"Не удалось подтвердить доступность страницы: {reason or ('HTTP ' + str(code))}."


def check_store(name, url):
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "de-DE,de;q=0.9,en;q=0.7",
    }
    started = time.monotonic()
    final_status = "network_error"
    http_status = None
    content_type = None
    final_url = url
    reason = None
    attempts = 0

    for attempts in range(1, MAX_ATTEMPTS + 1):
        request = Request(url, headers=headers)
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                http_status = response.status
                content_type = response.headers.get("Content-Type", "")
                final_url = response.geturl()
                final_status = classify_http(http_status)
                reason = None
        except HTTPError as exc:
            http_status = exc.code
            final_url = exc.geturl() or url
            final_status = classify_http(exc.code)
            reason = str(exc)
        except URLError as exc:
            underlying = exc.reason
            reason = str(underlying)
            if isinstance(underlying, (TimeoutError, socket.timeout)) or "timed out" in reason.lower():
                final_status = "timeout"
            else:
                final_status = "network_error"
        except (TimeoutError, socket.timeout) as exc:
            final_status = "timeout"
            reason = str(exc)
        except Exception as exc:  # Keep the whole store report even if one probe fails.
            final_status = "network_error"
            reason = f"{type(exc).__name__}: {exc}"

        if final_status not in ("timeout", "network_error") or attempts >= MAX_ATTEMPTS:
            break
        time.sleep(2)

    message = message_for(final_status, http_status, reason)
    result = {
        "store": name,
        "url": url,
        "final_url": final_url,
        "status": final_status,
        "ok": final_status == "online",
        "message": message,
        "http_status": http_status,
        "content_type": content_type,
        "attempts": attempts,
        "duration_ms": round((time.monotonic() - started) * 1000),
        "checked_at": utc_now(),
    }
    if reason:
        result["error"] = reason
    return result


def main():
    results = [check_store(name, url) for name, url in STORES.items()]
    report = {
        "checked_at": utc_now(),
        "probe_source": "GitHub Actions runner",
        "note": (
            "Это проверка HTTP-ответов из GitHub Actions, а не проверка наличия товаров. "
            "403/429, 404 и тайм-аут могут быть следствием защиты или сетевых ограничений "
            "и сами по себе не доказывают, что магазин недоступен покупателям."
        ),
        "stores": results,
    }

    with open("store-status.json", "w", encoding="utf-8") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
