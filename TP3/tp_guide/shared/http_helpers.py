"""Utilitaires HTTP communs (bibliothèque standard)."""

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse


class JSONHandler(BaseHTTPRequestHandler):
    def _request_id(self) -> str:
        return self.headers.get("X-Request-Id", "-")

    def _read_raw_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(length) if length else b""

    def _read_json_body(self) -> tuple[dict | None, str | None]:
        raw = self._read_raw_body()
        if not raw:
            return None, "Corps de requête vide"
        try:
            return json.loads(raw), None
        except json.JSONDecodeError:
            return None, "JSON invalide"

    def _path_without_query(self) -> str:
        return urlparse(self.path).path

    def _query_params(self) -> dict[str, list[str]]:
        return parse_qs(urlparse(self.path).query)

    def send_json(self, status: int, data: dict | list | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if data is not None:
            self.wfile.write(json.dumps(data).encode("utf-8"))

    def send_error_json(self, status: int, error: str, message: str, extra: dict | None = None) -> None:
        body = {"error": error, "message": message, "request_id": self._request_id()}
        if extra:
            body.update(extra)
        self.send_json(status, body)

    def log_message(self, format, *args):
        print(f"[{self._request_id()[:8]}] {self.address_string()} - {format % args}")
