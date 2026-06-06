"""Document Service — CRUD documents (port 8002)."""

import time
from http.server import HTTPServer

from shared.chaos import read_flags
from shared.http_helpers import JSONHandler
from shared.security import AUDIT
from shared import store

HOST, PORT = "127.0.0.1", 8112


class DocumentHandler(JSONHandler):
    def _user_context(self) -> tuple[str | None, list[str]]:
        user_id = self.headers.get("X-User-Id")
        roles_raw = self.headers.get("X-User-Roles", "")
        roles = [r.strip() for r in roles_raw.split(",") if r.strip()]
        return user_id, roles

    def _require_auth(self) -> tuple[str, list[str]] | None:
        user_id, roles = self._user_context()
        if not user_id:
            self.send_error_json(401, "unauthorized", "Authentification requise")
            return None
        return user_id, roles

    def do_GET(self):
        latency = read_flags().get("document_latency_seconds", 0)
        if latency > 0:
            time.sleep(latency)

        path = self._path_without_query()
        if path == "/health":
            self.send_json(200, {"status": "ok", "service": "documents"})
            return
        if path == "/api/v1/documents":
            self._list_documents()
            return
        if path.startswith("/api/v1/documents/"):
            doc_id = path.split("/")[-1]
            self._get_document(doc_id)
            return
        self.send_error_json(404, "not_found", f"Endpoint {path} inconnu")

    def do_POST(self):
        if self._path_without_query() == "/api/v1/documents":
            self._create_document()
            return
        self.send_error_json(404, "not_found", "Endpoint inconnu")

    def do_PUT(self):
        path = self._path_without_query()
        if path.startswith("/api/v1/documents/"):
            doc_id = path.split("/")[-1]
            self._update_document(doc_id)
            return
        self.send_error_json(404, "not_found", "Endpoint inconnu")

    def do_DELETE(self):
        path = self._path_without_query()
        if path.startswith("/api/v1/documents/"):
            doc_id = path.split("/")[-1]
            self._delete_document(doc_id)
            return
        self.send_error_json(404, "not_found", "Endpoint inconnu")

    def _list_documents(self):
        ctx = self._require_auth()
        if not ctx:
            return
        user_id, roles = ctx
        params = self._query_params()

        try:
            page = max(1, int(params.get("page", ["1"])[0]))
            per_page = min(100, max(1, int(params.get("per_page", ["20"])[0])))
        except ValueError:
            self.send_error_json(400, "validation_error", "Paramètres de pagination invalides")
            return

        tag_filter = params.get("tag", [None])[0]
        sort_field = params.get("sort", ["created_at"])[0]
        order = params.get("order", ["desc"])[0]

        if sort_field not in ("created_at", "title"):
            self.send_error_json(400, "validation_error", "sort invalide")
            return

        items = [
            doc for doc in store.documents.values()
            if store.can_read(user_id, roles, doc)
        ]
        if tag_filter:
            items = [d for d in items if tag_filter in d.get("tags", [])]

        reverse = order != "asc"
        items.sort(key=lambda d: d.get(sort_field, ""), reverse=reverse)

        total = len(items)
        start = (page - 1) * per_page
        page_items = items[start : start + per_page]

        self.send_json(200, {
            "data": [{k: v for k, v in d.items() if k != "content"} for d in page_items],
            "total": total,
            "page": page,
            "per_page": per_page,
        })

    def _get_document(self, doc_id: str):
        ctx = self._require_auth()
        if not ctx:
            return
        user_id, roles = ctx

        doc = store.documents.get(doc_id)
        if not doc:
            self.send_error_json(404, "not_found", "Document introuvable")
            return
        if not store.can_read(user_id, roles, doc):
            self.send_error_json(403, "forbidden", "Accès refusé")
            return
        self.send_json(200, doc)

    def _create_document(self):
        ctx = self._require_auth()
        if not ctx:
            return
        user_id, roles = ctx

        if not store.can_write(user_id, roles):
            self.send_error_json(403, "forbidden", "Rôle insuffisant pour créer")
            return

        idem_key = self.headers.get("Idempotency-Key", "").strip()
        if not idem_key:
            self.send_error_json(400, "validation_error", "Header Idempotency-Key requis")
            return

        if idem_key in store.idempotency_cache:
            self.send_json(201, store.idempotency_cache[idem_key])
            return

        content_length = int(self.headers.get("Content-Length", 0))
        if content_length > store.MAX_CONTENT_BYTES:
            self.send_error_json(413, "payload_too_large", "Contenu trop volumineux")
            return

        body, err = self._read_json_body()
        if err:
            self.send_error_json(400, "bad_request", err)
            return

        title = (body.get("title") or "").strip()
        content = (body.get("content") or "").strip()
        tags = body.get("tags") or []

        if not title or not content:
            self.send_error_json(400, "validation_error", "'title' et 'content' requis")
            return
        if len(title) > 200:
            self.send_error_json(400, "validation_error", "title max 200 caractères")
            return
        if not isinstance(tags, list) or len(tags) > 20:
            self.send_error_json(400, "validation_error", "tags invalide (max 20)")
            return

        now = store.iso(store.utcnow())
        doc_id = store.new_document_id()
        doc = {
            "id": doc_id,
            "title": title,
            "content": content,
            "tags": tags,
            "owner_id": user_id,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        }
        store.documents[doc_id] = doc

        response = {"id": doc_id, "title": title, "created_at": now}
        store.idempotency_cache[idem_key] = response
        AUDIT.log("document_created", user_id=user_id, doc_id=doc_id)
        self.send_json(201, response)

    def _update_document(self, doc_id: str):
        ctx = self._require_auth()
        if not ctx:
            return
        user_id, roles = ctx

        doc = store.documents.get(doc_id)
        if not doc:
            self.send_error_json(404, "not_found", "Document introuvable")
            return
        if not store.can_write(user_id, roles, doc):
            self.send_error_json(403, "forbidden", "Accès refusé")
            return

        body, err = self._read_json_body()
        if err:
            self.send_error_json(400, "bad_request", err)
            return

        client_version = body.get("version")
        if client_version is not None and int(client_version) != doc["version"]:
            self.send_error_json(409, "conflict", "Version obsolète du document")
            return

        title = (body.get("title") or doc["title"]).strip()
        content = (body.get("content") or doc["content"]).strip()
        tags = body.get("tags", doc.get("tags", []))

        doc["title"] = title
        doc["content"] = content
        doc["tags"] = tags
        doc["version"] += 1
        doc["updated_at"] = store.iso(store.utcnow())

        AUDIT.log("document_updated", user_id=user_id, doc_id=doc_id)
        self.send_json(200, {
            "id": doc_id,
            "title": title,
            "updated_at": doc["updated_at"],
            "version": doc["version"],
        })

    def _delete_document(self, doc_id: str):
        ctx = self._require_auth()
        if not ctx:
            return
        user_id, roles = ctx

        doc = store.documents.get(doc_id)
        if not doc:
            self.send_error_json(404, "not_found", "Document introuvable")
            return
        if not store.can_delete(user_id, roles, doc):
            self.send_error_json(403, "forbidden", "Accès refusé")
            return

        del store.documents[doc_id]
        AUDIT.log("document_deleted", user_id=user_id, doc_id=doc_id)
        self.send_no_content(204)


def run_server():
    server = HTTPServer((HOST, PORT), DocumentHandler)
    print(f"Document Service → http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
