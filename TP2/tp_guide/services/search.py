"""Search Service — recherche textuelle (port 8003)."""

import random
from http.server import HTTPServer

from shared.chaos import read_flags
from shared.http_helpers import JSONHandler
from shared import store

HOST, PORT = "127.0.0.1", 8113

_REQUEST_COUNT = 0


class SearchHandler(JSONHandler):
    def _user_context(self) -> tuple[str | None, list[str]]:
        user_id = self.headers.get("X-User-Id")
        roles_raw = self.headers.get("X-User-Roles", "")
        roles = [r.strip() for r in roles_raw.split(",") if r.strip()]
        return user_id, roles

    def do_GET(self):
        global _REQUEST_COUNT
        path = self._path_without_query()

        if path == "/health":
            self.send_json(200, {"status": "ok", "service": "search"})
            return

        if path != "/api/v1/search":
            self.send_error_json(404, "not_found", f"Endpoint {path} inconnu")
            return

        fail_every = read_flags().get("search_fail_every_n", 0)
        if fail_every > 0:
            _REQUEST_COUNT += 1
            if _REQUEST_COUNT % fail_every == 1:
                self.send_error_json(503, "service_unavailable", "Service en maintenance")
                return

        user_id, roles = self._user_context()
        if not user_id:
            self.send_error_json(401, "unauthorized", "Authentification requise")
            return

        params = self._query_params()
        query = (params.get("q", [""])[0] or "").strip()

        if not query:
            self.send_error_json(400, "validation_error", "Paramètre q requis")
            return
        if len(query) > 500:
            self.send_error_json(400, "validation_error", "Requête trop longue")
            return

        try:
            page = max(1, int(params.get("page", ["1"])[0]))
            per_page = min(50, max(1, int(params.get("per_page", ["20"])[0])))
        except ValueError:
            self.send_error_json(400, "validation_error", "Pagination invalide")
            return

        tag_filter = params.get("tag", [None])[0]
        q_lower = query.lower()

        results = []
        for doc in store.documents.values():
            if not store.can_read(user_id, roles, doc):
                continue
            if tag_filter and tag_filter not in doc.get("tags", []):
                continue
            haystack = f"{doc['title']} {doc['content']}".lower()
            if q_lower not in haystack:
                continue

            idx = haystack.find(q_lower)
            snippet_start = max(0, idx - 20)
            snippet = doc["content"][snippet_start : snippet_start + 80]
            score = 1.0 + random.random() * 0.5

            results.append({
                "id": doc["id"],
                "title": doc["title"],
                "snippet": snippet,
                "score": round(score, 2),
            })

        results.sort(key=lambda r: r["score"], reverse=True)
        total = len(results)
        start = (page - 1) * per_page
        page_results = results[start : start + per_page]

        self.send_json(200, {
            "results": page_results,
            "total": total,
            "page": page,
            "per_page": per_page,
        })


def run_server():
    server = HTTPServer((HOST, PORT), SearchHandler)
    print(f"Search Service → http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
