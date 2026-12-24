import base64
import hashlib
import http.server
import json
import re
import secrets
import urllib.parse
import webbrowser
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://obhuwybzhpaagiqrssjx.supabase.co"
KEY = "sb_publishable_RmWjxJPLOqusrnRIZzrmQA_QM1jkr15"
MAX_MINUTES = 24 * 60 + 59
REPEAT_SECONDS = 300
CALLBACK_PORT = 53682
REDIRECT = f"http://localhost:{CALLBACK_PORT}/callback"
LOGIN_SECONDS = 180
DONE_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Avalon Hover</title></head>
<body style="background:#14171d;color:white;font-family:Segoe UI,sans-serif;text-align:center;padding-top:80px">
<h2>{title}</h2><p style="color:#9aa3b2">{text}</p></body></html>"""

TIMER_PATTERNS = [
    (re.compile(r"(\d{1,2})\s*:\s*(\d{2})\s*:\s*(\d{2})"), lambda m: int(m[1]) * 60 + int(m[2])),
    (re.compile(r"(\d{1,2})\s*h\s*(\d{1,2})\s*m", re.I), lambda m: int(m[1]) * 60 + int(m[2])),
    (re.compile(r"(\d{1,2})\s*h\b", re.I), lambda m: int(m[1]) * 60),
    (re.compile(r"(\d{1,2})\s*m(?:in)?\b", re.I), lambda m: int(m[1])),
]
PORTAL_WORDS = re.compile(r"avalon|estrada|road", re.I)


class OnlineError(Exception):
    pass


class LoginNeeded(OnlineError):
    pass


def wait_for_code(timeout, done_title, done_text):
    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" in query or "error" in query:
                result["code"] = query.get("code", [None])[0]
                result["error"] = query.get("error_description", query.get("error", [None]))[0]
            page = DONE_PAGE.format(title=done_title, text=done_text).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page)

        def log_message(self, *args):
            pass

    try:
        server = http.server.HTTPServer(("127.0.0.1", CALLBACK_PORT), Handler)
    except OSError as exc:
        raise OnlineError(str(exc)) from None
    server.timeout = 1
    limit = time.time() + timeout
    with server:
        while "code" not in result and time.time() < limit:
            server.handle_request()
    if result.get("error"):
        raise OnlineError(result["error"])
    if not result.get("code"):
        raise OnlineError("login timeout")
    return result["code"]


def user_name(user):
    meta = (user or {}).get("user_metadata") or {}
    claims = meta.get("custom_claims") or {}
    return claims.get("global_name") or meta.get("full_name") or meta.get("name") or "Discord"


def read_minutes(texts):
    joined = " ".join(texts)
    for pattern, convert in TIMER_PATTERNS:
        found = pattern.search(joined)
        if found:
            minutes = convert(found)
            if 0 < minutes <= MAX_MINUTES:
                return minutes
    return None


def is_portal(texts):
    return any(PORTAL_WORDS.search(text) for text in texts)


class Online:
    def __init__(self, config, save_config):
        self.config = config
        self.save_config = save_config
        self.lock = threading.Lock()
        self.token = None
        self.expires = 0
        self.recent = {}

    @property
    def settings(self):
        return self.config.setdefault("online", {})

    @property
    def group(self):
        return self.settings.get("group")

    @property
    def user(self):
        return self.settings.get("user")

    @property
    def approved(self):
        return bool(self.group) and self.group.get("status") == "approved"

    @property
    def owner(self):
        return self.approved and self.group.get("role") == "owner"

    @property
    def enabled(self):
        return bool(self.settings.get("enabled")) and self.approved and bool(self.user)

    def set_enabled(self, value):
        self.settings["enabled"] = bool(value)
        self.save_config(self.config)

    def request(self, path, body, token=None):
        headers = {"apikey": KEY, "Content-Type": "application/json", "Authorization": f"Bearer {token or KEY}"}
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(URL + path, data=data, headers=headers, method="GET" if body is None else "POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                text = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(detail)
                detail = parsed.get("message") or parsed.get("msg") or parsed.get("error_description") or detail
            except ValueError:
                pass
            raise OnlineError(detail) from None
        except (urllib.error.URLError, TimeoutError) as exc:
            raise OnlineError(str(getattr(exc, "reason", exc))) from None
        return json.loads(text) if text else None

    def use_session(self, session):
        self.token = session["access_token"]
        self.expires = time.time() + int(session.get("expires_in", 3600)) - 60
        self.settings["refresh_token"] = session["refresh_token"]
        if session.get("user"):
            self.settings["user"] = user_name(session["user"])
        self.save_config(self.config)

    def logout(self):
        with self.lock:
            self.token = None
            for key in ("refresh_token", "user", "group"):
                self.settings.pop(key, None)
            self.settings["enabled"] = False
            self.save_config(self.config)

    def discord_login(self, done_title, done_text):
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        query = urllib.parse.urlencode({
            "provider": "discord",
            "redirect_to": REDIRECT,
            "code_challenge": challenge,
            "code_challenge_method": "s256",
        })
        webbrowser.open(f"{URL}/auth/v1/authorize?{query}")
        code = wait_for_code(LOGIN_SECONDS, done_title, done_text)
        with self.lock:
            self.use_session(self.request("/auth/v1/token?grant_type=pkce",
                                          {"auth_code": code, "code_verifier": verifier}))
        return self.user

    def login(self):
        if self.token and time.time() < self.expires:
            return self.token
        refresh = self.settings.get("refresh_token")
        if not refresh:
            raise LoginNeeded("discord login required")
        try:
            self.use_session(self.request("/auth/v1/token?grant_type=refresh_token", {"refresh_token": refresh}))
        except OnlineError:
            self.settings.pop("refresh_token", None)
            self.settings.pop("user", None)
            self.save_config(self.config)
            raise LoginNeeded("discord login required") from None
        return self.token

    def rpc(self, name, args):
        with self.lock:
            return self.request(f"/rest/v1/rpc/{name}", args, self.login())

    def keep_group(self, group, status, role):
        self.settings["group"] = {"id": group["id"], "code": group["code"], "name": group["name"],
                                  "status": status, "role": role}
        self.save_config(self.config)
        return self.settings["group"]

    def create_group(self, name):
        return self.keep_group(self.rpc("create_group", {"group_name": name}), "approved", "owner")

    def join_group(self, code):
        group = self.rpc("join_group", {"group_code": code})
        return self.keep_group(group, group["status"], "member")

    def check_status(self):
        group = self.group
        if not group or not self.user:
            return None
        status = self.rpc("group_status", {"target": group["id"]})
        if status == "none":
            self.settings.pop("group", None)
            self.settings["enabled"] = False
        else:
            group["status"] = status
        self.save_config(self.config)
        return status

    def requests(self):
        with self.lock:
            token = self.login()
            path = (f"/rest/v1/join_requests?group_id=eq.{self.group['id']}"
                    "&select=user_id,discord_name,requested_at&order=requested_at")
            return self.request(path, None, token) or []

    def answer(self, requester, accept):
        self.rpc("answer_request", {"target": self.group["id"], "requester": requester, "accept": accept})

    def should_save(self, origin, destination):
        pair = tuple(sorted((origin.lower(), destination.lower())))
        if origin.lower() == destination.lower() or time.time() - self.recent.get(pair, 0) < REPEAT_SECONDS:
            return False
        self.recent[pair] = time.time()
        return True

    def forget(self, origin, destination):
        self.recent.pop(tuple(sorted((origin.lower(), destination.lower()))), None)

    def save_connection(self, origin, destination, minutes):
        closes = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        self.rpc("save_connection", {
            "target": self.group["id"],
            "first_zone": origin,
            "second_zone": destination,
            "closes": closes.isoformat(),
        })

    def connections(self):
        with self.lock:
            token = self.login()
            path = f"/rest/v1/active_connections?group_id=eq.{self.group['id']}&select=zone_a,zone_b,closes_at"
            rows = self.request(path, None, token) or []
        now = datetime.now(timezone.utc)
        result = []
        for row in rows:
            closes = datetime.fromisoformat(row["closes_at"].replace("Z", "+00:00"))
            result.append((row["zone_a"], row["zone_b"], max(0, int((closes - now).total_seconds() // 60))))
        return result
