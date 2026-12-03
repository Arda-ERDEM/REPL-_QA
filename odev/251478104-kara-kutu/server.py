#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kara Kutu (251478104-kara-kutu) · Sıfır Bağımlılıklı HTTP 206 Akış ve JEV System-1 API Sunucusu.

Özellikler:
  - `POST /api/route`: JSON sözleşmeli JEV System-1 yönlendirme + Diferansiyel model kıyaslaması
  - `GET /api/catalog`: 15 acil durum / güvenlik klibinin meta verileri
  - `HTTP 206 Partial Content`: HTML5 `<video>` döngüsü ve kesintisiz geçiş için byte-range akışı
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from src.catalog import CLIPS, VALID_CATEGORIES  # noqa: E402
from src.router import load_dotenv_if_present, route_query  # noqa: E402

RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


class KaraKutuHandler(BaseHTTPRequestHandler):
    server_version = "KaraKutuHTTP/1.0"

    def log_message(self, fmt: str, *args) -> None:
        # Temiz konsol çıktısı
        sys.stderr.write(f"[kara-kutu] {self.command} {self.path} -> {fmt % args}\n")

    def _send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        req_path = unquote(parsed.path)

        if req_path == "/api/catalog":
            self._send_json(
                HTTPStatus.OK,
                {
                    "clips": CLIPS,
                    "categories": list(VALID_CATEGORIES),
                    "wait_loop": "clips/WAIT_LOOP.mp4",
                    "llm_configured": bool(os.environ.get("OPENROUTER_API_KEY", "").strip()),
                },
            )
            return

        if req_path in ("/", ""):
            req_path = "/index.html"

        # Dizin dışına çıkma (path traversal) koruması
        rel = req_path.lstrip("/")
        file_path = (BASE_DIR / rel).resolve()
        if not str(file_path).startswith(str(BASE_DIR.resolve())) or not file_path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Dosya bulunamadı."})
            return

        self._serve_file_with_range(file_path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/route":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Bilinmeyen uç nokta."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(min(length, 16384)).decode("utf-8", errors="replace")
            body = json.loads(raw_body) if raw_body.strip() else {}
        except Exception:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Geçersiz JSON gövdesi."})
            return

        query = body.get("query", "")
        engine = body.get("engine", "jev_hybrid")
        if engine not in ("jev_hybrid", "lexical_baseline", "openrouter_llm"):
            engine = "jev_hybrid"

        primary = route_query(query, engine=engine)
        baseline = route_query(query, engine="lexical_baseline")
        primary["differential"] = {
            "baseline_clip_id": baseline["clip_id"],
            "baseline_confidence": baseline["confidence"],
            "baseline_latency_ms": baseline["latency_ms"],
            "agreed": primary["clip_id"] == baseline["clip_id"],
        }
        self._send_json(HTTPStatus.OK, primary)

    def _serve_file_with_range(self, file_path: Path) -> None:
        size = file_path.stat().st_size
        ctype, _ = mimetypes.guess_type(str(file_path))
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype = f"{ctype}; charset=utf-8"

        range_hdr = self.headers.get("Range")
        if range_hdr:
            m = RANGE_RE.match(range_hdr.strip())
            if m:
                start_s, end_s = m.groups()
                start = int(start_s) if start_s else 0
                end = int(end_s) if end_s else size - 1
                end = min(end, size - 1)
                if 0 <= start <= end < size:
                    chunk_len = end - start + 1
                    self.send_response(HTTPStatus.PARTIAL_CONTENT)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                    self.send_header("Content-Length", str(chunk_len))
                    self.end_headers()
                    try:
                        with file_path.open("rb") as f:
                            f.seek(start)
                            self.wfile.write(f.read(chunk_len))
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                        pass
                    return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.end_headers()
        try:
            with file_path.open("rb") as f:
                self.wfile.write(f.read())
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass


def main() -> None:
    load_dotenv_if_present()
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("127.0.0.1", port), KaraKutuHandler)
    print(f"✈️  Kara Kutu Kokpit Simülatörü çalışıyor: http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSunucu kapatıldı.")
        server.server_close()


if __name__ == "__main__":
    main()
