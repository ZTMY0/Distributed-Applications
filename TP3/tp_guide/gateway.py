"""API Gateway — validation JSON client (TP 7.1/7.2) + routage vers pipeline wire."""

import json
from http.server import HTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from models.document import deserialize_document_v1, deserialize_document_v2, serialize_document
from models.user import deserialize_user, serialize_user
from shared.http_helpers import JSONHandler
from shared.security import AUDIT, check_payload_size, reject_unsafe_format
from shared import store

HOST, PORT = "127.0.0.1", 8190
WIRE_URL = "http://127.0.0.1:8121"

VALID_TOKEN = "secret-token-tp7"


class GatewayHandler(JSONHandler):
    def do_GET(self):
        path = self._path_without_query()
        if path == "/health":
            self.send_json(200, {"status": "ok", "service": "gateway"})
            return
        if path == "/api/v1/documents":
            docs = store.list_documents()
            self.send_json(200, {"documents": docs, "total": len(docs)})
            return
        if path.startswith("/api/v1/documents/"):
            doc_id = path.rsplit("/", 1)[-1]
            try:
                doc = store.get_document(int(doc_id))
            except ValueError:
                self.send_error_json(400, "bad_request", "ID invalide")
                return
            if not doc:
                self.send_error_json(404, "not_found", "Document introuvable")
                return
            self.send_json(200, doc)
            return
        self.send_error_json(404, "not_found", "Endpoint inconnu")

    def do_POST(self):
        path = self._path_without_query()
        if path == "/api/v1/documents":
            self._create_document()
        elif path == "/api/v1/users/validate":
            self._validate_user()
        elif path == "/api/v1/demo/tamper":
            self._demo_tamper()
        else:
            self.send_error_json(404, "not_found", "Endpoint inconnu")

    def _check_auth(self) -> bool:
        auth = self.headers.get("Authorization", "")
        if auth != f"Bearer {VALID_TOKEN}":
            self.send_error_json(401, "unauthorized", "Token manquant ou invalide")
            return False
        return True

    def _create_document(self):
        if not self._check_auth():
            return

        raw = self._read_raw_body()
        try:
            check_payload_size(raw)
        except ValueError:
            self.send_error_json(413, "payload_too_large", "Payload trop volumineux")
            return

        version = self.headers.get("X-Schema-Version", "v2")
        try:
            if version == "v1":
                doc = deserialize_document_v1(raw.decode("utf-8"))
            else:
                doc = deserialize_document_v2(raw.decode("utf-8"))
        except ValueError:
            AUDIT.log("validation_rejected", ip=self.client_address[0])
            self.send_error_json(400, "invalid_payload", "Payload invalide")
            return

        # Pipeline interne : JSON → Protobuf + HMAC via Wire Service
        try:
            result = self._forward_to_wire(serialize_document(doc))
        except (HTTPError, URLError, TimeoutError) as e:
            AUDIT.log("wire_unavailable", error=str(e))
            stored = store.save_document(doc)
            self.send_json(201, {"id": stored["id"], "title": stored["title"], "wire": "bypass"})
            return

        self.send_json(
            201,
            {
                "id": result["id"],
                "title": doc.title,
                "wire_format": result.get("wire_format"),
                "wire_size": result.get("wire_size"),
                "json_size": result.get("json_size"),
                "signature": result.get("signature"),
            },
        )

    def _validate_user(self):
        raw = self._read_raw_body()
        try:
            check_payload_size(raw)
            user = deserialize_user(raw.decode("utf-8"))
        except ValueError:
            self.send_error_json(400, "invalid_payload", "Payload invalide")
            return
        self.send_json(200, {"valid": True, "user": json.loads(serialize_user(user))})

    def _demo_tamper(self):
        """Lab sécurité — démontre l'échec HMAC si le payload est altéré."""
        body, err = self._read_json_body()
        if err:
            self.send_error_json(400, "bad_request", err)
            return

        wire_b64 = body.get("wire_b64", "")
        signature = body.get("signature", "")
        tampered = body.get("tamper", False)

        if tampered and wire_b64:
            import base64
            data = bytearray(base64.b64decode(wire_b64))
            if data:
                data[-1] ^= 0xFF
            wire_b64 = base64.b64encode(bytes(data)).decode("ascii")

        req = Request(
            f"{WIRE_URL}/internal/decode",
            data=json.dumps({"wire_b64": wire_b64, "signature": signature}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req, timeout=5) as resp:
                self.send_json(resp.status, json.loads(resp.read()))
        except HTTPError as e:
            self.send_json(e.code, json.loads(e.read()))

    def _forward_to_wire(self, payload_json: str) -> dict:
        req = Request(
            f"{WIRE_URL}/internal/encode",
            data=json.dumps({"format": "json", "payload": payload_json}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())


def run_server():
    server = HTTPServer((HOST, PORT), GatewayHandler)
    print(f"  API Gateway   → http://{HOST}:{PORT}")
    server.serve_forever()
