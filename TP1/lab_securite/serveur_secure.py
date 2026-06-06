#!/usr/bin/env python3
"""
Serveur SGDD SÉCURISÉ — JWT, rate limiting, audit, AuthZ par rôle.
Démontre les mitigations Zero Trust du lab sécurité.
"""

import json
import time
from http.server import HTTPServer, BaseHTTPRequestHandler

from audit_log import log_access
from jwt_utils import verify_jwt
from rate_limiter import RateLimiter

# En production : secret dans Vault, rotation régulière
JWT_SECRET = "cle-secrete-sgdd-en-vault-rotation-30j"
PORT = 8771

DOCUMENTS = {
    "1": {"id": 1, "titre": "Rapport Q3", "auteur": "Alice", "confidentiel": False},
    "2": {"id": 2, "titre": "Plan stratégique", "auteur": "Bob", "confidentiel": True},
    "3": {"id": 3, "titre": "Audit sécurité", "auteur": "Charlie", "confidentiel": True},
}

ROLE_PERMISSIONS = {
    "reader": {"read_public"},
    "writer": {"read_public", "read_confidential"},
    "admin": {"read_public", "read_confidential", "list_all"},
}

rate_limiter = RateLimiter(max_requests=10, window_seconds=10.0)


class SecureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        client_ip = self.client_address[0]

        if not rate_limiter.is_allowed(client_ip):
            self._send_json(429, {"error": "Trop de requêtes — rate limit atteint"})
            return

        token = self._extract_bearer_token()
        if not token:
            log_access("anonymous", "read", "-", client_ip, False, "Token manquant")
            self._send_json(401, {"error": "Authentification requise (Bearer JWT)"})
            return

        payload = verify_jwt(token, JWT_SECRET)
        if not payload:
            log_access("unknown", "read", "-", client_ip, False, "JWT invalide")
            self._send_json(403, {"error": "Token invalide ou expiré"})
            return

        user_id = payload.get("sub", "unknown")
        role = payload.get("role", "reader")
        permissions = ROLE_PERMISSIONS.get(role, set())

        path = self.path.strip("/")
        parts = path.split("/")

        if parts[0] != "documents":
            self._send_json(404, {"error": "Route inconnue"})
            return

        if len(parts) == 1:
            if "list_all" not in permissions:
                log_access(user_id, "list", "-", client_ip, False, f"Rôle {role} insuffisant")
                self._send_json(403, {"error": "Permission refusée pour lister"})
                return
            log_access(user_id, "list", "all", client_ip, True)
            self._send_json(200, list(DOCUMENTS.values()))
            return

        if len(parts) == 2 and parts[1] in DOCUMENTS:
            doc = DOCUMENTS[parts[1]]
            required = "read_confidential" if doc["confidentiel"] else "read_public"
            if required not in permissions:
                log_access(user_id, "read", parts[1], client_ip, False, f"Rôle {role} insuffisant")
                self._send_json(403, {"error": "Accès refusé à ce document"})
                return
            log_access(user_id, "read", parts[1], client_ip, True)
            self._send_json(200, doc)
            return

        self._send_json(404, {"error": "Document non trouvé"})

    def _extract_bearer_token(self) -> str | None:
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return auth[7:].strip()
        return None

    def _send_json(self, status_code, data):
        response = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    print("🔐 Serveur SÉCURISÉ — JWT + rate limit + audit + AuthZ")
    print(f"   http://127.0.0.1:{PORT}/documents/2  (nécessite un JWT valide)")
    HTTPServer(("127.0.0.1", PORT), SecureHandler).serve_forever()
