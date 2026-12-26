#!/usr/bin/env python3
"""A small local web server that answers addresses the way GitHub Pages does.

The rules below match what GitHub Pages did in the address test of 26 December
2026 (the published-site report on pull request 3). It is still a stand-in: only
the live check on the preview site (deploy.yml) records what the real host does.
The checks that open pages in a browser use this server, and so do the tests of
scripts/check_urls.py.

    python3 scripts/ghpages_emulator.py --site _site --base /winterfell-kittens --port 4173

Rules it follows, for a request path inside the site's base:
  /dir/            the folder's index.html, or 404
  /file.ext        the file, or 404
  /name            name.html if it exists, else a 301 to /name/ if that folder has an
                   index.html, else 404

Text files are sent gzipped to a browser that accepts it, as GitHub Pages does, so
that the page weights a check measures are the weights a visitor downloads.
"""

from __future__ import annotations

import argparse
import contextlib
import gzip
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".xml": "application/xml",
    ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".gif": "image/gif",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".pdf": "application/pdf",
    ".webmanifest": "application/manifest+json",
}
COMPRESSED = {".html", ".css", ".js", ".json", ".xml", ".txt", ".svg", ".webmanifest"}


def make_handler(site: Path, base: str, overrides: dict | None = None):
    overrides = overrides or {}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args) -> None:  # keep test output quiet
            pass

        def do_GET(self) -> None:  # noqa: N802 - name set by the standard library
            path = self.path.split("?", 1)[0]
            if path != base and not path.startswith(base + "/"):
                return self._send(404, b"outside the site")
            inner = path[len(base):] or "/"
            if inner in overrides:
                status, location = overrides[inner]
                return self._send(status, b"", location=location)
            relative = inner.lstrip("/")
            if inner.endswith("/"):
                return self._file(site / relative / "index.html")
            if (site / relative).is_file():
                return self._file(site / relative)
            if (site / f"{relative}.html").is_file():
                return self._file(site / f"{relative}.html")
            if (site / relative / "index.html").is_file():
                return self._send(301, b"", location=f"{base}{inner}/")
            return self._send(404, b"<!DOCTYPE html><title>Not found</title>")

        do_HEAD = do_GET  # noqa: N815 - a HEAD gets the same answer; the body is dropped in _send

        def _file(self, file: Path) -> None:
            if not file.is_file():
                return self._send(404, b"<!DOCTYPE html><title>Not found</title>")
            body = file.read_bytes()
            suffix = file.suffix.lower()
            zipped = suffix in COMPRESSED and "gzip" in self.headers.get("Accept-Encoding", "")
            if zipped:
                body = gzip.compress(body, compresslevel=6, mtime=0)
            self._send(200, body, content_type=TYPES.get(suffix, "application/octet-stream"), zipped=zipped)

        def _send(self, status: int, body: bytes, content_type: str = "text/html; charset=utf-8",
                  location: str | None = None, zipped: bool = False) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=600")
            if zipped:
                self.send_header("Content-Encoding", "gzip")
            if location:
                self.send_header("Location", location)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

    return Handler


@contextlib.contextmanager
def serve(site: Path, base: str = "", overrides: dict | None = None, port: int = 0):
    """Serves a built site folder under a base path and yields its address.

    overrides maps a path inside the site to (status, location), to act out a host
    that answers differently.
    """
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(site, base, overrides))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}{base}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--site", type=Path, required=True, help="the built site folder")
    parser.add_argument("--base", default="", help="the path the site is served under, such as /winterfell-kittens")
    parser.add_argument("--port", type=int, default=4173)
    args = parser.parse_args(argv)
    if not (args.site / "index.html").is_file():
        print(f"{args.site} holds no index.html. Build the site first.", file=sys.stderr)
        return 2
    with serve(args.site, args.base.rstrip("/"), port=args.port) as address:
        print(f"Serving {args.site} at {address}/", flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
