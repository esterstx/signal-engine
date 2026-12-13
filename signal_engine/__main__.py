import argparse
import json
from pathlib import Path

import httpx

from .analytics import audit_series
from .gtm import audit_container
from .report import save_report
from .tracking import inspect_browser
from .web import audit


def main():
    parser = argparse.ArgumentParser(prog="signal-engine")
    sub = parser.add_subparsers(dest="command", required=True)

    web = sub.add_parser("web", help="Auditoria de HTML e indícios de tags")
    web.add_argument("url")
    web.add_argument("--browser", action="store_true")
    web.add_argument("--expected", type=Path)
    web.add_argument("--wait-ms", type=int, default=4000)

    gtm = sub.add_parser("gtm", help="Auditoria de exportação JSON")
    gtm.add_argument("file", type=Path)

    analytics = sub.add_parser("anomalies", help="Variações em série de indicadores")
    analytics.add_argument("file", type=Path)
    analytics.add_argument("--window", type=int, default=7)
    analytics.add_argument("--threshold", type=float, default=0.4)

    for command in (web, gtm, analytics):
        command.add_argument("--output", type=Path)

    args = parser.parse_args()
    try:
        if args.command == "web":
            if args.expected and not args.browser:
                raise ValueError("--expected requer --browser.")
            result = {"web": audit(args.url)}
            if args.browser:
                expected = json.loads(args.expected.read_text(encoding="utf-8-sig")) if args.expected else []
                if not isinstance(expected, list):
                    raise ValueError("O plano de eventos deve ser uma lista JSON.")
                result["tracking"] = inspect_browser(args.url, expected, args.wait_ms)
        elif args.command == "gtm":
            result = {"gtm": audit_container(json.loads(args.file.read_text(encoding="utf-8-sig")))}
        else:
            result = {"analytics": audit_series(args.file, args.window, args.threshold)}
        if args.output:
            save_report(result, args.output)
            print(f"Relatório: {args.output}")
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, httpx.HTTPError, ImportError, KeyError, TypeError) as exc:
        parser.exit(1, f"Erro: {exc}\n")


if __name__ == "__main__":
    main()
