"""API Gateway — point d'entrée unique (port 8080)."""

import json
from http.server import HTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from shared.http_helpers import JSONHandler
from shared.security import (
    AUDIT,
    DOCUMENTS_WRITE_LIMITER,
    GLOBAL_LIMITER,
    LOGIN_LIMITER,
    SEARCH_LIMITER,
)
from shared import store

HOST, PORT = "127.0.0.1", 8190

AUTH_URL = "http://127.0.0.1:8111"
DOCUMENTS_URL = "http://127.0.0.1:8112"
SEARCH_URL = "http://127.0.0.1:8113"

PUBLIC_PATHS = {"/health", "/api/v1/auth/login"}
AUTH_ONLY_PATHS = {"/api/v1/auth/verify", "/api/v1/auth/logout"}


class GatewayHandler(JSONHandler):
  def do_GET(self):
      self._dispatch("GET")

  def do_POST(self):
      self._dispatch("POST")

  def do_PUT(self):
      self._dispatch("PUT")

  def do_DELETE(self):
      self._dispatch("DELETE")

  def _dispatch(self, method: str):
      path = self._path_without_query()
      client_ip = self.client_address[0]

      if not GLOBAL_LIMITER.allow(client_ip):
          self.send_response(429)
          self.send_header("Retry-After", str(GLOBAL_LIMITER.retry_after(client_ip)))
          self.send_header("Content-Type", "application/json")
          self.end_headers()
          self.wfile.write(json.dumps({
              "error": "rate_limited",
              "message": "Trop de requêtes",
          }).encode())
          return

      if path == "/health":
          self._health()
          return

      if path == "/api/v1/auth/login":
          if not LOGIN_LIMITER.allow(client_ip):
              self.send_response(429)
              self.send_header("Retry-After", str(LOGIN_LIMITER.retry_after(client_ip)))
              self.send_header("Content-Type", "application/json")
              self.end_headers()
              self.wfile.write(json.dumps({
                  "error": "rate_limited",
                  "message": "Trop de tentatives de connexion",
              }).encode())
              AUDIT.log("login_rate_limited", ip=client_ip)
              return
          self._proxy(method, AUTH_URL, path, auth_required=False)
          return

      if path in AUTH_ONLY_PATHS:
          self._proxy(method, AUTH_URL, path, auth_required=False)
          return

      if path == "/api/v1/search" or path.startswith("/api/v1/search?"):
          user_key = self._user_rate_key()
          if user_key and not SEARCH_LIMITER.allow(user_key):
              self.send_response(429)
              self.send_header("Retry-After", str(SEARCH_LIMITER.retry_after(user_key)))
              self.send_header("Content-Type", "application/json")
              self.end_headers()
              self.wfile.write(json.dumps({
                  "error": "rate_limited",
                  "message": "Quota recherche dépassé",
              }).encode())
              return
          self._proxy(method, SEARCH_URL, self.path, auth_required=True)
          return

      if path.startswith("/api/v1/documents"):
          if method == "POST":
              user_key = self._user_rate_key() or client_ip
              if not DOCUMENTS_WRITE_LIMITER.allow(user_key):
                  self.send_response(429)
                  self.send_header("Retry-After", str(DOCUMENTS_WRITE_LIMITER.retry_after(user_key)))
                  self.send_header("Content-Type", "application/json")
                  self.end_headers()
                  self.wfile.write(json.dumps({
                      "error": "rate_limited",
                      "message": "Quota création dépassé",
                  }).encode())
                  return
          self._proxy(method, DOCUMENTS_URL, self.path, auth_required=True)
          return

      self.send_error_json(404, "not_found", f"Endpoint {path} inconnu")

  def _user_rate_key(self) -> str | None:
      token = self._extract_token()
      session = store.verify_token(token) if token else None
      return session["user_id"] if session else None

  def _extract_token(self) -> str | None:
      auth = self.headers.get("Authorization", "")
      if auth.startswith("Bearer "):
          return auth[7:]
      return None

  def _verify_session(self) -> dict | None:
      token = self._extract_token()
      if not token:
          return None
      return store.verify_token(token)

  def _health(self):
      services = {}
      for name, base in [("auth", AUTH_URL), ("documents", DOCUMENTS_URL), ("search", SEARCH_URL)]:
          try:
              with urlopen(f"{base}/health", timeout=2) as resp:
                  services[name] = "ok" if resp.status == 200 else "degraded"
          except (HTTPError, URLError, TimeoutError):
              services[name] = "down"

      self.send_json(200, {
          "status": "ok",
          "timestamp": store.iso(store.utcnow()),
          "services": services,
      })

  def _proxy(self, method: str, backend_base: str, path: str, auth_required: bool):
      extra_headers = {}

      if auth_required:
          session = self._verify_session()
          if not session:
              self.send_error_json(401, "unauthorized", "Token manquant ou invalide")
              AUDIT.log("access_denied", path=path, reason="no_token")
              return
          extra_headers["X-User-Id"] = session["user_id"]
          extra_headers["X-User-Roles"] = ",".join(session["roles"])

      body = None
      if method in ("POST", "PUT"):
          length = int(self.headers.get("Content-Length", 0))
          if length > 0:
              body = self.rfile.read(length)

      url = f"{backend_base}{path}"
      headers = {
          "Content-Type": self.headers.get("Content-Type", "application/json"),
          "X-Request-Id": self.headers.get("X-Request-Id", "-"),
      }
      if self.headers.get("Authorization"):
          headers["Authorization"] = self.headers.get("Authorization")
      if self.headers.get("Idempotency-Key"):
          headers["Idempotency-Key"] = self.headers.get("Idempotency-Key")
      headers.update(extra_headers)

      req = Request(url, data=body, method=method)
      for key, value in headers.items():
          req.add_header(key, value)

      try:
          with urlopen(req, timeout=30) as resp:
              resp_body = resp.read()
              self.send_response(resp.status)
              for header in ("Content-Type", "Retry-After"):
                  if resp.headers.get(header):
                      self.send_header(header, resp.headers[header])
              self.end_headers()
              if resp_body:
                  self.wfile.write(resp_body)

      except HTTPError as e:
          err_body = e.read()
          self.send_response(e.code)
          if e.headers.get("Content-Type"):
              self.send_header("Content-Type", e.headers["Content-Type"])
          if e.headers.get("Retry-After"):
              self.send_header("Retry-After", e.headers["Retry-After"])
          self.end_headers()
          if err_body:
              self.wfile.write(err_body)

      except URLError as e:
          self.send_error_json(503, "service_unavailable", str(e.reason))


def run_server():
    server = HTTPServer((HOST, PORT), GatewayHandler)
    print(f"API Gateway → http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
