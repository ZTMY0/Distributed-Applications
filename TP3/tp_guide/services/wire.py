"""Service interne — pipeline Protobuf + HMAC (simule le flux réseau TP 7.3 + Lab)."""

import base64
import json
from http.server import HTTPServer

from models.document import deserialize_document_v2, serialize_document
from protobuf.document_codec import Document, document_to_proto, proto_to_dict
from shared.hmac_signing import sign_bytes, verify_bytes
from shared.http_helpers import JSONHandler
from shared.security import AUDIT, MAX_WIRE_PAYLOAD, check_payload_size, reject_unsafe_format
from shared import store

HOST, PORT = "127.0.0.1", 8121


class WireHandler(JSONHandler):
    """Reçoit un document JSON validé, encode Protobuf, signe HMAC, stocke."""

    def do_POST(self):
        path = self._path_without_query()
        if path == "/internal/encode":
            self._encode_pipeline()
        elif path == "/internal/decode":
            self._decode_pipeline()
        else:
            self.send_error_json(404, "not_found", "Endpoint inconnu")

    def do_GET(self):
        if self._path_without_query() == "/health":
            self.send_json(200, {"status": "ok", "service": "wire"})
        else:
            self.send_error_json(404, "not_found", "Endpoint inconnu")

    def _encode_pipeline(self):
        raw = self._read_raw_body()
        try:
            check_payload_size(raw)
        except ValueError:
            self.send_error_json(413, "payload_too_large", "Payload trop volumineux")
            return

        if not raw:
            self.send_error_json(400, "bad_request", "Corps de requête vide")
            return
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            self.send_error_json(400, "bad_request", "JSON invalide")
            return

        fmt = body.get("format", "json")
        try:
            reject_unsafe_format(fmt)
        except ValueError:
            self.send_error_json(400, "forbidden_format", "Format interdit sur le réseau")
            return

        payload = body.get("payload", "")
        try:
            doc = deserialize_document_v2(payload if isinstance(payload, str) else json.dumps(payload))
        except ValueError:
            AUDIT.log("deserialize_failed", stage="encode", ip=self.client_address[0])
            self.send_error_json(400, "invalid_payload", "Payload invalide")
            return

        pb = document_to_proto(doc)
        wire_bytes = pb.SerializeToString()
        signature = sign_bytes(wire_bytes)

        stored = store.save_document(doc)
        AUDIT.log("document_encoded", id=stored["id"], wire_size=len(wire_bytes))

        self.send_json(
            200,
            {
                "id": stored["id"],
                "wire_format": "protobuf",
                "wire_size": len(wire_bytes),
                "signature": signature,
                "wire_b64": base64.b64encode(wire_bytes).decode("ascii"),
                "json_size": len(serialize_document(doc)),
            },
        )

    def _decode_pipeline(self):
        body, err = self._read_json_body()
        if err:
            self.send_error_json(400, "bad_request", err)
            return

        wire_b64 = body.get("wire_b64", "")
        signature = body.get("signature", "")
        try:
            wire_bytes = base64.b64decode(wire_b64)
            check_payload_size(wire_bytes, MAX_WIRE_PAYLOAD)
        except (ValueError, Exception):
            self.send_error_json(400, "invalid_wire", "Données wire invalides")
            return

        if not verify_bytes(wire_bytes, signature):
            AUDIT.log("hmac_failed", ip=self.client_address[0])
            self.send_error_json(403, "tampered", "Intégrité compromise — HMAC invalide")
            return

        pb = Document()
        try:
            pb.ParseFromString(wire_bytes)
        except ValueError:
            self.send_error_json(400, "decode_failed", "Décodage Protobuf échoué")
            return

        AUDIT.log("document_decoded", id=pb.id)
        self.send_json(200, {"document": proto_to_dict(pb), "verified": True})


def run_server():
    server = HTTPServer((HOST, PORT), WireHandler)
    print(f"  Wire Service  → http://{HOST}:{PORT}")
    server.serve_forever()
