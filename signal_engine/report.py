import json
from html import escape


def render_html(data):
    sections = []
    for name, value in data.items():
        body = escape(json.dumps(value, ensure_ascii=False, indent=2))
        sections.append(f"<section><h2>{escape(name)}</h2><pre>{body}</pre></section>")
    return """<!doctype html>
<html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Signal Engine — relatório</title>
<style>
body{font:15px/1.6 system-ui,sans-serif;color:#20242a;max-width:960px;margin:40px auto;padding:0 20px}
h1{font-size:32px}h2{font-size:18px}section{border-top:1px solid #d8dde3;padding:12px 0}
pre{background:#f4f5f7;padding:16px;white-space:pre-wrap;overflow-wrap:anywhere}
</style><h1>Signal Engine</h1><p>Diagnóstico técnico · resultados observados</p>""" + "".join(sections) + "</html>"


def save_report(data, path):
    if path.suffix.lower() == ".html":
        content = render_html(data)
    elif path.suffix.lower() == ".json":
        content = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        raise ValueError("Use extensão .html ou .json.")
    with path.open("x", encoding="utf-8") as handle:
        handle.write(content + "\n")
