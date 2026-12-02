"""
Server UI Interaktif Lokal — PyGraphDB Studio
----------------------------------------------
Menjalankan server HTTP lokal berbasis Python standard library (`http.server`)
yang menyajikan aset statis dari folder `public/` dan meneruskan endpoint `/api/*`
ke `api_core.py`.

Cara menjalankan:
    python ui_app.py
"""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import threading
from typing import Any
from urllib.parse import urlparse
import webbrowser

from api_core import LocalAppState, handle_api_get, handle_api_post

PUBLIC_DIR = Path(__file__).resolve().parent / "public"
STATE = LocalAppState()


class GraphRequestHandler(BaseHTTPRequestHandler):
    """Handler API JSON dan file statis untuk penggunaan lokal."""

    server_version = "PyGraphDBStudio/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        if args and str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)

    def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_static(self, rel_path: str) -> None:
        clean = "index.html" if rel_path in {"", "/"} else rel_path.lstrip("/")
        target = (PUBLIC_DIR / clean).resolve()
        if not str(target).startswith(str(PUBLIC_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File tidak ditemukan")
            return

        mime_type, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header(
            "Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
            return

        if parsed.path.startswith("/api/"):
            status, payload = handle_api_get(parsed.path, state=STATE)
            self._send_json(payload, status=status)
            return

        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json({"error": f"JSON tidak valid: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        status, payload = handle_api_post(parsed.path, body, state=STATE)
        self._send_json(payload, status=status)


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    for candidate_port in range(port, port + 20):
        try:
            return ThreadingHTTPServer((host, candidate_port), GraphRequestHandler)
        except OSError:
            continue
    return ThreadingHTTPServer((host, 0), GraphRequestHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="PyGraphDB Studio - Web UI Interaktif")
    parser.add_argument("--port", type=int, default=8765, help="Port server lokal")
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Jangan buka browser otomatis saat server dimulai",
    )
    args = parser.parse_args()

    server = create_server(port=args.port)
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}"

    print(f"PyGraphDB Studio berjalan di: {url}")
    print("Tekan Ctrl+C untuk menghentikan server.")

    if not args.no_open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
