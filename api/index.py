"""
Vercel Python Serverless Function Entrypoint
--------------------------------------------
Menangani seluruh request `/api/*` di Vercel menggunakan Python standard library
(`BaseHTTPRequestHandler`) tanpa dependensi eksternal.
"""

from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import sys
from typing import Any
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api_core import handle_api_get, handle_api_post  # noqa: E402


class handler(BaseHTTPRequestHandler):
    """Handler standar yang dikenali oleh runtime Python Vercel."""

    def _resolve_api_path(self) -> str:
        parsed = urlparse(self.path)
        path = parsed.path
        if path in {"/api/index", "/api/index.py"}:
            qs = parse_qs(parsed.query)
            subpath = qs.get("__path", [""])[0].lstrip("/")
            if subpath:
                return f"/api/{subpath}"
        return path

    def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self._resolve_api_path()
        status, payload = handle_api_get(path, state=None)
        self._send_json(payload, status=status)

    def do_POST(self) -> None:
        path = self._resolve_api_path()
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json({"error": f"JSON tidak valid: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        status, payload = handle_api_post(path, body, state=None)
        self._send_json(payload, status=status)
