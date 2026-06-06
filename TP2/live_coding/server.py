"""Mini API HTTP — Séance 6 live coding (Exemple 1)."""

import json
import uuid
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler

documents_db = {}
VALID_TOKEN = "secret-token-abc123"


class APIHandler(BaseHTTPRequestHandler):
    """Gestionnaire de requêtes HTTP pour notre mini API."""

    def _send_json(self, status_code, data):
        """Envoie une réponse JSON avec le code de statut donné."""
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def _check_auth(self):
        """Vérifie le header Authorization. Retourne True si valide."""
        auth = self.headers.get("Authorization", "")
        if auth != f"Bearer {VALID_TOKEN}":
            self._send_json(401, {
                "error": "unauthorized",
                "message": "Token manquant ou invalide",
            })
            return False
        return True

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {
                "status": "ok",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "documents_count": len(documents_db),
            })
            return

        self._send_json(404, {
            "error": "not_found",
            "message": f"Endpoint {self.path} inconnu",
        })

    def do_POST(self):
        if self.path != "/documents":
            self._send_json(404, {
                "error": "not_found",
                "message": f"Endpoint {self.path} inconnu",
            })
            return

        if not self._check_auth():
            return

        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._send_json(400, {
                "error": "bad_request",
                "message": "Corps de requête vide",
            })
            return

        try:
            raw_body = self.rfile.read(content_length)
            body = json.loads(raw_body)
        except json.JSONDecodeError:
            self._send_json(400, {
                "error": "bad_request",
                "message": "JSON invalide",
            })
            return

        title = body.get("title", "").strip()
        content = body.get("content", "").strip()

        if not title or not content:
            self._send_json(400, {
                "error": "validation_error",
                "message": "'title' et 'content' sont requis",
            })
            return

        if len(title) > 200:
            self._send_json(400, {
                "error": "validation_error",
                "message": "'title' ne doit pas dépasser 200 caractères",
            })
            return

        doc_id = str(uuid.uuid4())
        documents_db[doc_id] = {
            "id": doc_id,
            "title": title,
            "content": content,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        self._send_json(201, documents_db[doc_id])

    def log_message(self, format, *args):
        request_id = self.headers.get("X-Request-Id", "-")
        print(f"[{request_id[:8]}] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8080), APIHandler)
    print("Serveur démarré sur http://127.0.0.1:8080")
    server.serve_forever()
