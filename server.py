"""Local Sõidab app server with SQLite accounts and per-user favorites."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import socket
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
APP_FILE = ROOT / os.environ.get("SOIDAB_HTML", "index.html")
if not APP_FILE.exists():
    APP_FILE = ROOT / "soidab (1).html"
DB_FILE = Path(os.environ.get("SOIDAB_DB", str(ROOT / "soidab.sqlite3")))
HOST = os.environ.get("SOIDAB_HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", os.environ.get("SOIDAB_PORT", "8000")))
COOKIE_SECURE = os.environ.get("SOIDAB_COOKIE_SECURE", "0").lower() in ("1", "true", "yes")
SESSION_SECONDS = 30 * 24 * 60 * 60
PBKDF2_ROUNDS = 260_000
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,24}$")


def connect_db() -> sqlite3.Connection:
    db = sqlite3.connect(DB_FILE, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize_db() -> None:
    with connect_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                username_key TEXT NOT NULL UNIQUE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS sessions_expiry_idx ON sessions(expires_at);
            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                stop_id TEXT NOT NULL,
                name TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                code TEXT,
                description TEXT,
                created_at INTEGER NOT NULL,
                PRIMARY KEY(user_id, stop_id)
            );
            """
        )


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)
    return salt.hex(), digest.hex()


class Handler(BaseHTTPRequestHandler):
    server_version = "SoidabLocal/1.0"

    def log_message(self, _format: str, *args: object) -> None:
        # Keep the terminal quiet; the app stores no request logs.
        return

    def send_json(self, status: int, payload: dict, extra_headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Vigane päring.") from exc
        if length < 1 or length > 16_384:
            raise ValueError("Päringu sisu on tühi või liiga suur.")
        try:
            value = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Vigane JSON-päring.") from exc
        if not isinstance(value, dict):
            raise ValueError("Vigane päring.")
        return value

    def cookie_token(self) -> str | None:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except Exception:
            return None
        morsel = cookie.get("soidab_session")
        return morsel.value if morsel else None

    def current_user(self) -> sqlite3.Row | None:
        token = self.cookie_token()
        if not token:
            return None
        token_hash = hashlib.sha256(token.encode("ascii", "ignore")).hexdigest()
        now = int(time.time())
        with connect_db() as db:
            return db.execute(
                """SELECT users.id, users.username
                   FROM sessions JOIN users ON users.id = sessions.user_id
                   WHERE sessions.token_hash = ? AND sessions.expires_at > ?""",
                (token_hash, now),
            ).fetchone()

    def create_session(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
        expires = int(time.time()) + SESSION_SECONDS
        with connect_db() as db:
            db.execute("DELETE FROM sessions WHERE expires_at <= ?", (int(time.time()),))
            db.execute("INSERT INTO sessions(token_hash, user_id, expires_at) VALUES(?, ?, ?)", (token_hash, user_id, expires))
        secure = "; Secure" if COOKIE_SECURE else ""
        return f"soidab_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={SESSION_SECONDS}{secure}"

    def api_error(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/health":
            self.send_json(200, {"ok": True})
            return
        if path == "/api/me":
            user = self.current_user()
            if not user:
                self.api_error(401, "Logi sisse.")
                return
            self.send_json(200, {"user": {"id": user["id"], "username": user["username"]}})
            return
        if path == "/api/favorites":
            user = self.current_user()
            if not user:
                self.api_error(401, "Logi sisse, et näha oma lemmikuid.")
                return
            with connect_db() as db:
                rows = db.execute(
                    "SELECT stop_id, name, lat, lon, code, description FROM favorites WHERE user_id = ? ORDER BY created_at, name",
                    (user["id"],),
                ).fetchall()
            favorites = [
                {"id": r["stop_id"], "name": r["name"], "lat": r["lat"], "lon": r["lon"], "code": r["code"], "desc": r["description"]}
                for r in rows
            ]
            self.send_json(200, {"favorites": favorites})
            return
        if path in ("/", "/index.html", "/soidab%20(1).html", "/soidab%20%281%29.html"):
            try:
                body = APP_FILE.read_bytes()
            except OSError:
                self.send_error(500, "Rakenduse HTML-faili ei leitud.")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        try:
            payload = self.read_json()
        except ValueError as exc:
            self.api_error(400, str(exc))
            return

        if path == "/api/auth/register":
            username = str(payload.get("username", "")).strip()
            password = payload.get("password", "")
            if not USERNAME_RE.fullmatch(username):
                self.api_error(400, "Kasutajanimi peab olema 3–24 märki: tähed, numbrid või alakriips.")
                return
            if not isinstance(password, str) or not 8 <= len(password) <= 128:
                self.api_error(400, "Parool peab olema 8–128 märki pikk.")
                return
            salt, password_hash = hash_password(password)
            try:
                with connect_db() as db:
                    cursor = db.execute(
                        "INSERT INTO users(username, username_key, password_salt, password_hash, created_at) VALUES(?, ?, ?, ?, ?)",
                        (username, username.casefold(), salt, password_hash, int(time.time())),
                    )
                    user_id = cursor.lastrowid
            except sqlite3.IntegrityError:
                self.api_error(409, "See kasutajanimi on juba kasutusel.")
                return
            cookie = self.create_session(user_id)
            self.send_json(201, {"user": {"id": user_id, "username": username}}, {"Set-Cookie": cookie})
            return

        if path == "/api/auth/login":
            username = str(payload.get("username", "")).strip()
            password = payload.get("password", "")
            if not isinstance(password, str) or len(password) > 128:
                self.api_error(401, "Kasutajanimi või parool on vale.")
                return
            with connect_db() as db:
                user = db.execute("SELECT id, username, password_salt, password_hash FROM users WHERE username_key = ?", (username.casefold(),)).fetchone()
            if not user:
                self.api_error(401, "Kasutajanimi või parool on vale.")
                return
            _, candidate = hash_password(password, user["password_salt"])
            if not hmac.compare_digest(candidate, user["password_hash"]):
                self.api_error(401, "Kasutajanimi või parool on vale.")
                return
            cookie = self.create_session(user["id"])
            self.send_json(200, {"user": {"id": user["id"], "username": user["username"]}}, {"Set-Cookie": cookie})
            return

        if path == "/api/auth/logout":
            token = self.cookie_token()
            if token:
                token_hash = hashlib.sha256(token.encode("ascii", "ignore")).hexdigest()
                with connect_db() as db:
                    db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
            secure = "; Secure" if COOKIE_SECURE else ""
            expired = f"soidab_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0{secure}"
            self.send_json(200, {"ok": True}, {"Set-Cookie": expired})
            return

        if path == "/api/favorites":
            user = self.current_user()
            if not user:
                self.api_error(401, "Logi sisse, et lemmikpeatusi salvestada.")
                return
            fav = payload.get("favorite", {})
            if not isinstance(fav, dict):
                self.api_error(400, "Lemmikpeatuse andmed on vigased.")
                return
            stop_id = str(fav.get("id", ""))[:200]
            name = str(fav.get("name", ""))[:200]
            try:
                lat, lon = float(fav.get("lat")), float(fav.get("lon"))
            except (TypeError, ValueError):
                self.api_error(400, "Peatuse koordinaadid on vigased.")
                return
            if not stop_id or not name or not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                self.api_error(400, "Lemmikpeatuse andmed on vigased.")
                return
            code = str(fav.get("code") or "")[:80] or None
            desc = str(fav.get("desc") or "")[:300] or None
            with connect_db() as db:
                db.execute(
                    """INSERT INTO favorites(user_id, stop_id, name, lat, lon, code, description, created_at)
                       VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(user_id, stop_id) DO UPDATE SET name=excluded.name, lat=excluded.lat,
                         lon=excluded.lon, code=excluded.code, description=excluded.description""",
                    (user["id"], stop_id, name, lat, lon, code, desc, int(time.time())),
                )
            self.send_json(200, {"ok": True})
            return

        self.send_error(404)

    def do_DELETE(self) -> None:
        if urlsplit(self.path).path != "/api/favorites":
            self.send_error(404)
            return
        user = self.current_user()
        if not user:
            self.api_error(401, "Logi sisse, et lemmikpeatusi muuta.")
            return
        try:
            payload = self.read_json()
        except ValueError as exc:
            self.api_error(400, str(exc))
            return
        fav = payload.get("favorite", {})
        stop_id = str(fav.get("id", ""))[:200] if isinstance(fav, dict) else ""
        if not stop_id:
            self.api_error(400, "Peatuse ID puudub.")
            return
        with connect_db() as db:
            db.execute("DELETE FROM favorites WHERE user_id = ? AND stop_id = ?", (user["id"], stop_id))
        self.send_json(200, {"ok": True})


if __name__ == "__main__":
    initialize_db()
    print(f"Sõidab töötab selles arvutis: http://127.0.0.1:{PORT}/")
    if HOST == "0.0.0.0":
        try:
            local_ips = socket.gethostbyname_ex(socket.gethostname())[2]
        except OSError:
            local_ips = []
        addresses = sorted({ip for ip in local_ips if not ip.startswith(("127.", "169.254."))})
        for address in addresses:
            print(f"Samas Wi-Fi/LAN-võrgus ava: http://{address}:{PORT}/")
        if not addresses:
            print("Teise arvutiga ühendumiseks leia selle arvuti IPv4-aadress Windowsi võrguseadetest.")
    print(f"SQLite andmebaas: {DB_FILE}")
    try:
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nServer suleti.")
