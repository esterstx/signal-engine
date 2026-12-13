from urllib.parse import urljoin, urlsplit, urldefrag

import httpx
from bs4 import BeautifulSoup


def normalize_url(url):
    if "://" not in url:
        url = "https://" + url
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Informe uma URL HTTP ou HTTPS sem credenciais.")
    return urldefrag(url)[0]


def origin(url):
    parsed = urlsplit(url)
    return parsed.scheme, parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80)


def issue(code, severity, detail, recommendation):
    return dict(code=code, severity=severity, detail=detail, recommendation=recommendation)


def inspect_html(html, url, headers=None):
    soup = BeautifulSoup(html, "html.parser")
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    findings = []
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    description = soup.find("meta", attrs={"name": "description"})
    description = (description.get("content") or "").strip() if description else ""
    headings = [h.get_text(" ", strip=True) for h in soup.select("h1")]
    canonical = soup.select_one('link[rel~="canonical"]')
    robots = soup.select_one('meta[name="robots" i]')
    viewport = soup.select_one('meta[name="viewport" i]')
    images = soup.select("img")
    missing_alt = sum(not img.has_attr("alt") for img in images)

    if not title:
        findings.append(issue("title_missing", "medium", "Página sem título.", "Defina um título específico para a página."))
    if not description:
        findings.append(issue("description_missing", "medium", "Meta description ausente ou vazia.", "Escreva uma descrição relevante."))
    if len(headings) != 1:
        findings.append(issue("h1_count", "low", f"{len(headings)} elementos H1.", "Revise a hierarquia de títulos; a contagem isolada não é um erro conclusivo."))
    if not viewport:
        findings.append(issue("viewport_missing", "medium", "Meta viewport ausente.", "Configure o viewport e teste o layout mobile."))
    if not canonical or not canonical.get("href"):
        findings.append(issue("canonical_missing", "low", "Canonical não declarado.", "Avalie se a página precisa de canonical explícito."))
    if missing_alt:
        findings.append(issue("alt_missing", "medium", f"{missing_alt} imagens sem atributo alt.", "Adicione alternativas textuais; use alt vazio em imagens decorativas."))
    if urlsplit(url).scheme != "https":
        findings.append(issue("http", "high", "Página entregue por HTTP.", "Configure HTTPS e redirecionamento."))
    if "content-security-policy" not in headers:
        findings.append(issue("csp_missing", "low", "CSP não observado nos cabeçalhos HTTP.", "Avalie uma política de conteúdo em modo report-only antes de aplicá-la."))
    if urlsplit(url).scheme == "https" and "strict-transport-security" not in headers:
        findings.append(issue("hsts_missing", "low", "HSTS não observado.", "Avalie HSTS após validar a cobertura HTTPS."))

    links = set()
    external = set()
    base = soup.find("base", href=True)
    base_url = urljoin(url, base["href"]) if base else url
    for tag in soup.select("a[href]"):
        href = tag["href"].strip()
        if not href or href.startswith("#"):
            continue
        try:
            target = urldefrag(urljoin(base_url, href))[0]
            parsed = urlsplit(target)
            if parsed.scheme not in ("http", "https") or parsed.username or parsed.password:
                continue
            # Não seguir URLs com parâmetros, que podem conter tokens ou disparar ações.
            if parsed.query:
                continue
            if origin(target) == origin(url):
                links.add(target)
            else:
                external.add(parsed.hostname)
        except ValueError:
            continue

    return {
        "title": title,
        "description_present": bool(description),
        "h1": headings,
        "canonical_present": bool(canonical and canonical.get("href")),
        "robots": (robots.get("content") or "") if robots else "",
        "images": len(images),
        "images_without_alt": missing_alt,
        "forms": len(soup.select("form")),
        "internal_links": sorted(links),
        "external_domains": sorted(external),
        "findings": findings,
    }


def audit(url):
    url = normalize_url(url)
    with httpx.Client(timeout=15, follow_redirects=True, max_redirects=5,
                      headers={"User-Agent": "SignalEngine/0.1"}) as client:
        with client.stream("GET", url) as response:
            response.raise_for_status()
            if "html" not in response.headers.get("content-type", "").lower():
                raise ValueError("A resposta não parece ser HTML.")
            data = bytearray()
            for chunk in response.iter_bytes():
                data.extend(chunk)
                if len(data) > 3_000_000:
                    raise ValueError("HTML excede o limite de 3 MB.")
            final_url = str(response.url)
            html = data.decode(response.encoding or "utf-8", errors="replace")
            result = inspect_html(html, final_url, response.headers)
            result.update(url=final_url, status=response.status_code, html_bytes=len(data))
    from .tracking import detect_tags
    result["tracking_hints"] = detect_tags(html)
    return result
