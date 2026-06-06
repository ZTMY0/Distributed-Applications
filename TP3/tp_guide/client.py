#!/usr/bin/env python3
"""Client HTTP minimal pour le TP guidé Séance 7."""

import json
import urllib.error
import urllib.request

BASE_URL = "http://127.0.0.1:8190"
TOKEN = "secret-token-tp7"


class SerializationClient:
    def __init__(self, base_url: str = BASE_URL, token: str = TOKEN):
        self.base_url = base_url.rstrip("/")
        self.token = token

    def _request(self, method: str, path: str, body: dict | None = None, headers: dict | None = None):
        url = f"{self.base_url}{path}"
        data = json.dumps(body).encode() if body is not None else None
        hdrs = {"Content-Type": "application/json"}
        if headers:
            hdrs.update(headers)
        if self.token and path != "/api/v1/users/validate":
            hdrs["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read()
                return resp.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raw = e.read()
            return e.code, json.loads(raw) if raw else {"error": str(e)}

    def health(self):
        return self._request("GET", "/health")

    def create_document(self, payload: dict, schema_version: str = "v2"):
        return self._request(
            "POST",
            "/api/v1/documents",
            body=payload,
            headers={"X-Schema-Version": schema_version},
        )

    def list_documents(self):
        return self._request("GET", "/api/v1/documents")

    def validate_user(self, payload: dict):
        return self._request("POST", "/api/v1/users/validate", body=payload)

    def demo_tamper(self, wire_b64: str, signature: str, tamper: bool = False):
        return self._request(
            "POST",
            "/api/v1/demo/tamper",
            body={"wire_b64": wire_b64, "signature": signature, "tamper": tamper},
        )


if __name__ == "__main__":
    c = SerializationClient()
    print("Health:", c.health())
    status, doc = c.create_document(
        {"id": 1, "title": "Test TP7", "author": "Alice", "tags": ["tp"], "classification": "internal"}
    )
    print(f"Create: HTTP {status}", doc)
