#!/usr/bin/env python3
# PURPOSE: Serve the Base Liquidator static web front end from this repository with a simple read-only local web server.
"""PURPOSE: Serve the repository over local HTTP so the Base Liquidator site pages open at /site/index.html."""
from __future__ import annotations

import argparse
import http.server
import os
import sys
from pathlib import Path


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path in ("/", ""):
            self.send_response(302)
            self.send_header("Location", "/site/index.html")
            self.end_headers()
            return
        super().do_GET()


def main() -> int:
    ap = argparse.ArgumentParser(description="Serve the Base Liquidator site from the repository root.")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    handler = lambda *a, **kw: Handler(*a, directory=args.root, **kw)  # noqa: E731
    with http.server.ThreadingHTTPServer((args.host, args.port), handler) as httpd:
        print(f"Serving Base Liquidator from {args.root}")
        print(f"Open http://localhost:{args.port}/site/index.html")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("Server stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
