"""Auth Service — login, verify, logout (port 8001)."""

from http.server import HTTPServer

from shared.http_helpers import JSONHandler
from shared.security import AUDIT
from shared import store

HOST, PORT = "127.0.0.1", 8111


class AuthHandler(JSONHandler):
    def do_GET(self):
        path = self._path_without_query()
        if path == "/health":
            self.send_json(200, {"status": "ok", "service": "auth"})
            return
        if path == "/api/v1/auth/verify":
            self._verify()
            return
        self.send_error_json(404, "not_found", f"Endpoint {path} inconnu")

    def do_POST(self):
        path = self._path_without_query()
        if path == "/api/v1/auth/login":
            self._login()
        elif path == "/api/v1/auth/logout":
            self._logout()
        else:
            self.send_error_json(404, "not_found", f"Endpoint {path} inconnu")

    def _extract_token(self) -> str | None:
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return auth[7:]
        return None

    def _login(self):
        body, err = self._read_json_body()
        if err:
            self.send_error_json(400, "bad_request", err)
            return

        username = (body.get("username") or "").strip()
        password = body.get("password") or ""

        if len(username) < 3 or len(password) < 8:
            self.send_error_json(400, "validation_error", "Identifiants invalides")
            return

        user = store.USERS.get(username)
        if not user or user["password"] != password:
            AUDIT.log("login_failed", username=username, ip=self.client_address[0])
            self.send_error_json(401, "unauthorized", "Identifiants invalides")
            return

        result = store.create_token(user["user_id"], user["roles"])
        AUDIT.log("login_success", user_id=user["user_id"], ip=self.client_address[0])
        self.send_json(200, result)

    def _verify(self):
        token = self._extract_token()
        session = store.verify_token(token) if token else None
        if not session:
            self.send_error_json(401, "unauthorized", "Token invalide ou expiré")
            return
        self.send_json(200, {
            "valid": True,
            "user_id": session["user_id"],
            "roles": session["roles"],
        })

    def _logout(self):
        token = self._extract_token()
        session = store.verify_token(token) if token else None
        if not session:
            self.send_error_json(401, "unauthorized", "Token invalide ou expiré")
            return
        store.revoke_token(token)
        AUDIT.log("logout", user_id=session["user_id"])
        self.send_no_content(204)


def run_server():
    server = HTTPServer((HOST, PORT), AuthHandler)
    print(f"Auth Service → http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
