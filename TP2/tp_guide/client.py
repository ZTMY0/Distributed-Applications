"""Client du système documentaire avec politiques de fiabilité (TP 6.2)."""

import json
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from shared.reliability import POLICIES, RetryPolicy, execute_with_policy


class DocSystemClient:
    """Client HTTP pour l'API Gateway avec cache et politiques par opération."""

    def __init__(self, base_url: str = "http://127.0.0.1:8190"):
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None
        self._search_cache: dict[str, dict] = {}
        self._document_cache: dict[str, dict] = {}

    def _raw_request(
        self,
        method: str,
        path: str,
        data: dict | None = None,
        policy: RetryPolicy | None = None,
        idempotency_key: str | None = None,
        query: dict | None = None,
    ) -> tuple[int | None, dict, dict]:
        timeout = policy.timeout if policy else 10

        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urlencode(query)}"

        body_bytes = None
        if data is not None:
            body_bytes = json.dumps(data).encode("utf-8")

        req = Request(url, data=body_bytes, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("X-Request-Id", str(uuid.uuid4()))

        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        if idempotency_key:
            req.add_header("Idempotency-Key", idempotency_key)

        try:
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                body = json.loads(raw) if raw else {}
                headers = dict(resp.headers)
                return resp.status, body, headers

        except HTTPError as e:
            raw = e.read().decode("utf-8")
            try:
                body = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                body = {"error": raw}
            headers = dict(e.headers)
            return e.code, body, headers

        except URLError as e:
            return None, {"error": str(e.reason)}, {}

    def _call(self, method, path, policy_name, **kwargs):
        policy = POLICIES[policy_name]

        def do_request():
            return self._raw_request(
                method, path, policy=policy,
                idempotency_key=kwargs.pop("idempotency_key", None),
                data=kwargs.get("data"),
                query=kwargs.get("query"),
            )

        if policy.max_retries == 0:
            return do_request()[:2]

        status, body, _ = execute_with_policy(do_request, policy)
        return status, body

    def login(self, username: str, password: str) -> tuple[int, dict]:
        status, body = self._call(
            "POST", "/api/v1/auth/login", "auth_login",
            data={"username": username, "password": password},
        )
        if status == 200:
            self.token = body.get("token")
        return status, body

    def logout(self) -> tuple[int, dict]:
        status, body = self._call("POST", "/api/v1/auth/logout", "auth_logout")
        if status == 204:
            self.token = None
            return status, {}
        return status, body

    def list_documents(self, page: int = 1, per_page: int = 20, **filters) -> tuple[int, dict]:
        query = {"page": page, "per_page": per_page, **filters}
        return self._call("GET", "/api/v1/documents", "documents_get", query=query)

    def get_document(self, doc_id: str, use_cache: bool = True) -> tuple[int, dict]:
        if use_cache and doc_id in self._document_cache:
            return 200, self._document_cache[doc_id]

        status, body = self._call(
            "GET", f"/api/v1/documents/{doc_id}", "documents_get",
        )
        if status == 200:
            self._document_cache[doc_id] = body
        elif use_cache and doc_id in self._document_cache:
            print("  📦 Fallback cache local (S1)")
            return 200, self._document_cache[doc_id]
        return status, body

    def create_document(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
        idempotency_key: str | None = None,
    ) -> tuple[int, dict]:
        key = idempotency_key or str(uuid.uuid4())
        return self._call(
            "POST", "/api/v1/documents", "documents_post",
            data={"title": title, "content": content, "tags": tags or []},
            idempotency_key=key,
        )

    def update_document(self, doc_id: str, **fields) -> tuple[int, dict]:
        return self._call(
            "PUT", f"/api/v1/documents/{doc_id}", "documents_put",
            data=fields,
        )

    def delete_document(self, doc_id: str) -> tuple[int, dict]:
        status, body = self._call(
            "DELETE", f"/api/v1/documents/{doc_id}", "documents_delete",
        )
        if status == 204:
            self._document_cache.pop(doc_id, None)
            return status, {}
        return status, body

    def search(self, query: str, use_cache_fallback: bool = True, **params) -> tuple[int, dict]:
        cache_key = f"{query}:{params}"
        status, body = self._call(
            "GET", "/api/v1/search", "search_query",
            query={"q": query, **params},
        )
        if status == 200:
            self._search_cache[cache_key] = body
            return status, body

        if use_cache_fallback and cache_key in self._search_cache:
            print("  📦 Fallback cache recherche (S2)")
            cached = {**self._search_cache[cache_key], "cached": True}
            return 200, cached

        return status, body


if __name__ == "__main__":
    client = DocSystemClient()
    print("Login editor…")
    status, data = client.login("editor", "editorpass")
    print(f"  → {status} {data}")

    print("\nCréation document…")
    status, doc = client.create_document(
        "Rapport TP6",
        "Communication, APIs et fiabilité en Python.",
        tags=["tp", "api"],
    )
    print(f"  → {status} {doc}")

    if status == 201:
        print("\nRecherche…")
        status, results = client.search("fiabilité")
        print(f"  → {status} total={results.get('total')}")
