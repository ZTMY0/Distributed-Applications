#!/usr/bin/env python3
"""
Serveur SGDD VULNÉRABLE — sans authentification ni rate limiting.
Illustre les failles du live coding : tout le monde peut lire tous les documents.
"""

import json
import time
from http.server import HTTPServer, BaseHTTPRequestHandler

DOCUMENTS = {
    "1": {"id": 1, "titre": "Rapport Q3", "auteur": "Alice", "confidentiel": False},
    "2": {"id": 2, "titre": "Plan stratégique", "auteur": "Bob", "confidentiel": True},
    "3": {"id": 3, "titre": "Audit sécurité", "auteur": "Charlie", "confidentiel": True},
}


class VulnerableHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.strip("/")
        parts = path.split("/")

        if parts[0] == "documents":
            if len(parts) == 1:
                self._send_json(200, list(DOCUMENTS.values()))
            elif len(parts) == 2 and parts[1] in DOCUMENTS:
                doc = DOCUMENTS[parts[1]]
                print(f"⚠️  Accès NON authentifié au document {parts[1]} depuis {self.client_address[0]}")
                self._send_json(200, doc)
            else:
                self._send_json(404, {"error": "Document non trouvé"})
        else:
            self._send_json(404, {"error": "Route inconnue"})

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
    port = 8770
    print("🚨 Serveur VULNÉRABLE — aucune authentification")
    print(f"   http://127.0.0.1:{port}/documents/2  (document confidentiel accessible !)")
    HTTPServer(("127.0.0.1", port), VulnerableHandler).serve_forever()
