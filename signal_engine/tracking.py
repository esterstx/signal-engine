import re
from collections import Counter
from urllib.parse import parse_qs, urlsplit


PATTERNS = {
    "gtm": r"\bGTM-[A-Z0-9]+\b",
    "ga4": r"\bG-[A-Z0-9]{4,}\b",
    "google_ads": r"\bAW-\d+\b",
}


def detect_tags(html):
    result = {name: sorted(set(re.findall(pattern, html, flags=re.I)))
              for name, pattern in PATTERNS.items()}
    result["meta_pixel_hint"] = bool(re.search(r"connect\.facebook\.net|(?:\bfbq\s*\()", html, re.I))
    result["gtag_hint"] = bool(re.search(r"\bgtag\s*\(|googletagmanager\.com/gtag/js", html, re.I))
    return result


def ga4_events(url, body=""):
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if not (host == "google-analytics.com" or host.endswith(".google-analytics.com")
            or host == "analytics.google.com" or host.endswith(".analytics.google.com")):
        return []
    if parsed.path != "/g/collect":
        return []
    query = parse_qs(parsed.query)
    rows = body.splitlines() if body else [""]
    result = []
    for row in rows:
        params = {**query, **parse_qs(row)}
        event = params.get("en", [""])[0]
        if event:
            result.append({"event": event, "measurement_id": params.get("tid", [""])[0]})
    return result


def compare_events(events, expected):
    counts = Counter((e["measurement_id"], e["event"]) for e in events)
    checks = []
    for rule in expected:
        event = rule["event"]
        measurement_id = rule.get("measurement_id")
        minimum = rule.get("min", 1)
        maximum = rule.get("max")
        if not isinstance(event, str) or not event or type(minimum) is not int or minimum < 0:
            raise ValueError("Regra inválida.")
        if maximum is not None and (type(maximum) is not int or maximum < minimum):
            raise ValueError("Limites de contagem inválidos.")
        count = sum(n for (mid, name), n in counts.items()
                    if name == event and (measurement_id is None or mid == measurement_id))
        status = "missing" if count < minimum else "excess" if maximum is not None and count > maximum else "pass"
        checks.append({"event": event, "measurement_id": measurement_id, "count": count, "status": status})
    return checks


def inspect_browser(url, expected=(), wait_ms=4000):
    from playwright.sync_api import sync_playwright
    from .web import normalize_url

    if not 0 <= wait_ms <= 30000:
        raise ValueError("wait_ms deve estar entre 0 e 30000.")
    events = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.on("request", lambda request: events.extend(ga4_events(request.url, request.post_data or "")))
            page.goto(normalize_url(url), wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(wait_ms)
            layer = page.evaluate("""() => {
                if (!Array.isArray(window.dataLayer)) return [];
                return window.dataLayer.filter(x => x && typeof x === 'object' && typeof x.event === 'string')
                    .map(x => ({event: x.event, keys: Object.keys(x).sort()}));
            }""")
            return {"network_events": events, "data_layer": layer,
                    "checks": compare_events(events, expected),
                    "scope": "Carregamento inicial, sem cliques ou consentimento explícito.",
                    "wait_ms": wait_ms}
        finally:
            browser.close()
