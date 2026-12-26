"""A small local web server for trying scripts/check_urls.py end to end.

It answers the way GitHub Pages is expected to answer. That expectation is an
assumption written down in code. It is not evidence about GitHub Pages: only the
live check on the preview site (deploy.yml) records what the real host does.

Rules it follows, for a request path inside the site's base:
  /dir/            the folder's index.html, or 404
  /file.ext        the file, or 404
  /name            name.html if it exists, else a 301 to /name/ if that folder has an
                   index.html, else 404
"""

from __future__ import annotations

import contextlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".xml": "application/xml"}


def make_handler(site: Path, base: str, overrides: dict | None = None):
    overrides = overrides or {}

    class Handler(BaseHTTPRequestHandler):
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

        def _file(self, file: Path) -> None:
            if not file.is_file():
                return self._send(404, b"<!DOCTYPE html><title>Not found</title>")
            self._send(200, file.read_bytes(), content_type=TYPES.get(file.suffix, "application/octet-stream"))

        def _send(self, status: int, body: bytes, content_type: str = "text/html; charset=utf-8", location: str | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            if location:
                self.send_header("Location", location)
            self.end_headers()
            self.wfile.write(body)

    return Handler


@contextlib.contextmanager
def serve(site: Path, base: str = "", overrides: dict | None = None):
    """Serves a built site folder under a base path and yields its address.

    overrides maps a path inside the site to (status, location), to act out a host
    that answers differently.
    """
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(site, base, overrides))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}{base}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
