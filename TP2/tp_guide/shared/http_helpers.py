"""Utilitaires HTTP communs (bibliothèque standard)."""

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse


class JSONHandler(BaseHTTPRequestHandler):
    """Handler de base avec helpers JSON."""

    def _request_id(self) -> str:
        return self.headers.get("X-Request-Id", "-")

    def _read_json_body(self) -> tuple[dict | None, str | None]:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return None, "Corps de requête vide"
        try:
            raw = self.rfile.read(length)
            return json.loads(raw), None
        except json.JSONDecodeError:
            return None, "JSON invalide"

    def _query_params(self) -> dict[str, list[str]]:
        parsed = urlparse(self.path)
        return parse_qs(parsed.query)

    def _path_without_query(self) -> str:
        return urlparse(self.path).path

    def send_json(self, status: int, data: dict | list | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if data is not None:
            self.wfile.write(json.dumps(data).encode("utf-8"))

    def send_error_json(
        self,
        status: int,
        error: str,
        message: str,
        extra: dict | None = None,
    ) -> None:
        body = {
            "error": error,
            "message": message,
            "request_id": self._request_id(),
        }
        if extra:
            body.update(extra)
        self.send_json(status, body)

    def send_no_content(self, status: int = 204) -> None:
        self.send_response(status)
        self.end_headers()

    def log_message(self, format, *args):
        print(f"[{self._request_id()[:8]}] {self.address_string()} - {format % args}")
