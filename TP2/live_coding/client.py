"""Client HTTP avec timeout et X-Request-Id — Séance 6 live coding (Exemple 2)."""

import json
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def api_request(method, url, data=None, token=None, timeout=10):
    """
    Effectue une requête HTTP vers l'API.

    Retourne : (status_code, response_dict)
    """
    body_bytes = None
    if data is not None:
        body_bytes = json.dumps(data).encode("utf-8")

    req = Request(url, data=body_bytes, method=method)
    req.add_header("Content-Type", "application/json")

    request_id = str(uuid.uuid4())
    req.add_header("X-Request-Id", request_id)
    print(f"[{request_id[:8]}] {method} {url}")

    if token:
        req.add_header("Authorization", f"Bearer {token}")

    try:
        with urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            print(f"  ✅ {resp.status}")
            return resp.status, body

    except HTTPError as e:
        error_body = {}
        try:
            error_body = json.loads(e.read().decode("utf-8"))
        except Exception:
            pass
        print(f"  ❌ HTTP {e.code}: {error_body}")
        return e.code, error_body

    except URLError as e:
        print(f"  🔌 Erreur réseau: {e.reason}")
        return None, {"error": str(e.reason)}


if __name__ == "__main__":
    BASE = "http://127.0.0.1:8080"
    TOKEN = "secret-token-abc123"

    print("--- GET /health ---")
    api_request("GET", f"{BASE}/health")

    print("\n--- POST /documents (avec auth) ---")
    api_request(
        "POST",
        f"{BASE}/documents",
        data={"title": "Mon doc", "content": "Contenu du document"},
        token=TOKEN,
        timeout=5,
    )

    print("\n--- POST /documents (sans auth → 401) ---")
    api_request(
        "POST",
        f"{BASE}/documents",
        data={"title": "Test", "content": "X"},
    )
