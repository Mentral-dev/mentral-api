"""HTTPS-only client for Mentral ID API."""

import functools
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


DEFAULT_API_URL = "https://server.tail116c85.ts.net"


class APIError(Exception):
    """The API could not complete the verification."""


class AccessDenied(Exception):
    """The checked user does not have permission."""


ROLE = {
    "developer": "🌐 Developer", "owner": "👑 Владелец",
    "admin": "⭐ Администратор", "moderator": "👨‍💼 Модератор",
    "tester": "🧪 Тестер", "user": "👤 Игрок",
    "frozen": "❄️ Заморожен", "banned": "☠️ Забанен",
    "superuser": "⚡ Суперпользователь",
}
LEVEL = {1: "1 ур.", 2: "2 ур.", 3: "3 ур.", 4: "4 ур."}


class MentralAPI:
    def __init__(self, api_key=None, *, api_url=DEFAULT_API_URL, timeout=5, bot=None, admin_key=None):
        self.api_key = api_key or os.getenv("MENTRAL_API_KEY") or os.getenv("OPENBOT_API_KEY")
        self.admin_key = admin_key or os.getenv("MENTRAL_ADMIN_API_KEY") or os.getenv("OPENBOT_ADMIN_API_KEY")
        if not self.api_key:
            raise ValueError("An API key is required")
        self.api_url = api_url.rstrip("/")
        if not self.api_url.startswith("https://"):
            raise ValueError("API URL must use HTTPS")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.timeout = timeout
        self.bot = bot

    def _request(self, path, params=None, *, method="GET", payload=None, admin=False):
        url = self.api_url + path
        if params:
            url += "?" + urlencode(params)
        headers = {"X-API-Key": self.api_key, "Accept": "application/json"}
        if admin:
            if not self.admin_key:
                raise APIError("Admin API key is required for this operation")
            headers["X-Admin-Key"] = self.admin_key
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode("utf-8")
        request = Request(url, data=body, method=method, headers=headers)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
        except HTTPError as exc:
            raise APIError(f"API returned HTTP {exc.code}") from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise APIError("Mentral ID API is unavailable or returned invalid JSON") from exc
        if not isinstance(result, dict):
            raise APIError("Unexpected API response")
        return result

    def _get(self, path, params=None):
        return self._request(path, params)

    def _post(self, path, payload, *, admin=False):
        return self._request(path, method="POST", payload=payload, admin=admin)

    @staticmethod
    def _valid_user_id(user_id):
        if type(user_id) is not int or user_id <= 0:
            raise ValueError("user_id must be a positive integer")
        return user_id

    def get_user(self, user_id):
        return self._get(f"/api/user/{self._valid_user_id(user_id)}")

    def get_status(self, user_id):
        return self.get_user(user_id)["status"]

    def get_level(self, user_id):
        return self.get_user(user_id)["level"]

    def get_id(self, user_id):
        """Old SQLite tuple shape for compatibility; None for unknown users."""
        result = self._get(f"/api/legacy/account/{self._valid_user_id(user_id)}")
        row = result.get("data")
        if row is None:
            return None
        if not isinstance(row, list) or len(row) < 11:
            raise APIError("Invalid legacy account data")
        return tuple(row)

    def get_global_ban(self, user_id):
        """Read an active central ban; raises APIError if service is unavailable."""
        result = self._get(f"/api/global-ban/{self._valid_user_id(user_id)}")
        if type(result.get("banned")) is not bool:
            raise APIError("API response lacks global ban status")
        return result

    def is_globally_banned(self, user_id):
        """Backward compatible check: true for either global ban kind."""
        user = self.get_user(user_id)
        if user.get("status") in ("banned", "frozen"):
            return True
        global_ban = user.get("global_ban")
        if global_ban is None:
            global_ban = self.get_global_ban(user_id)
        if type(global_ban.get("banned")) is not bool:
            raise APIError("API response lacks global ban status")
        return global_ban["banned"]

    def is_globally_hard_banned(self, user_id):
        return self.get_global_ban(user_id)["kind"] == "global_hard_ban"

    def check_global_access(self, user_id, action="game"):
        """Check central restrictions for a feature, without changing role data."""
        if not isinstance(action, str):
            raise ValueError("action must be a string")
        action = action.strip().lower()
        if action not in {"start", "profile", "settings", "game", "shop", "trade",
                          "reward", "support", "ban_info"}:
            raise ValueError("Unknown action")
        user = self.get_user(user_id)
        if user.get("status") in ("banned", "frozen"):
            return action in {"ban_info", "support"}
        ban = self.get_global_ban(user_id)
        if not ban["banned"]:
            return True
        if ban["kind"] == "global_hard_ban":
            return action in {"ban_info", "support"}
        return action in {"start", "profile", "settings", "ban_info", "support"}

    def global_ban(self, user_id, duration, reason, *, actor_id):
        return self._global_ban_issue(user_id, "global_ban", duration, reason, actor_id)

    def global_hard_ban(self, user_id, duration, reason, *, actor_id):
        return self._global_ban_issue(user_id, "global_hard_ban", duration, reason, actor_id)

    def _global_ban_issue(self, user_id, kind, duration, reason, actor_id):
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Reason is required")
        result = self._post("/api/global-ban", {
            "user_id": self._valid_user_id(user_id),
            "actor_id": self._valid_user_id(actor_id), "kind": kind,
            "duration": duration, "reason": reason.strip(),
        })
        if result.get("ok") is not True:
            raise APIError("Global ban was not applied")
        return result

    def global_unban(self, user_id, *, actor_id):
        return self._global_ban_lift(user_id, "global_ban", actor_id)

    def global_unhard_ban(self, user_id, *, actor_id):
        return self._global_ban_lift(user_id, "global_hard_ban", actor_id)

    def _global_ban_lift(self, user_id, kind, actor_id):
        result = self._post("/api/global-ban/lift", {
            "user_id": self._valid_user_id(user_id),
            "actor_id": self._valid_user_id(actor_id), "kind": kind,
        })
        return result.get("ok") is True

    def get_user_level(self, user_id):
        number = self.get_level(user_id)
        return LEVEL.get(number, f"{number} ур.")

    def check_dev_tester_level(self, user_id, required_level=1):
        return self.check_access(user_id, ("developer", "tester"), level=required_level)

    def is_dev_or_owner(self, user_id):
        return self.check_access(user_id, ("developer", "owner"), level=1)

    def get_developers_count(self):
        return self._get("/api/legacy/developers/count")["count"]

    def get_active_bots(self, user_id):
        return self._get(f"/api/legacy/account/{self._valid_user_id(user_id)}/bots")["bots"]

    def register_bot_activity(self, user_id, bot_name):
        return self._post("/api/legacy/bots/register", {
            "user_id": self._valid_user_id(user_id), "bot_name": bot_name,
        })["ok"]

    def create_id(self, user_id, name, emoji=None):
        return self._post("/api/legacy/account/create", {
            "user_id": self._valid_user_id(user_id), "name": name, "emoji": emoji,
        })["tag"]

    def update_bio(self, user_id, bio):
        return self._post("/api/legacy/account/bio", {
            "user_id": self._valid_user_id(user_id), "bio": bio,
        }, admin=True)["ok"]

    def set_status(self, user_id, new_status, level=1):
        return self._post("/api/legacy/account/status", {
            "user_id": self._valid_user_id(user_id), "status": new_status, "level": level,
        }, admin=True)["ok"]

    def toggle_dev_mode(self, user_id):
        return self._post("/api/legacy/account/dev-mode", {
            "user_id": self._valid_user_id(user_id),
        }, admin=True)["enabled"]

    def check_access(self, user_id, statuses=None, level=1):
        """Check the user's exact status (one or several) and minimum level.

        ``check_access(user_id)`` retains the server's existing access policy.
        ``check_access(user_id, ("developer", "tester"), level=2)`` uses OR.
        Unknown/unavailable user data never grants access.
        """
        self._valid_user_id(user_id)
        if type(level) is not int or level < 1:
            raise ValueError("level must be a positive integer")

        if statuses is None:
            if level != 1:
                raise ValueError("statuses are required when level is specified")
            result = self._get(f"/api/check_access/{user_id}")
            if type(result.get("allowed")) is not bool:
                raise APIError("API response lacks an allowed flag")
            return result["allowed"]

        if isinstance(statuses, str):
            requested = (statuses,)
        elif isinstance(statuses, (tuple, list, set, frozenset)):
            requested = statuses
        else:
            raise ValueError("statuses must be a string or a collection of strings")

        if not requested or any(not isinstance(s, str) or not s.strip() for s in requested):
            raise ValueError("statuses must contain one or more non-empty strings")

        allowed_statuses = {status.strip().lower() for status in requested}
        user = self.get_user(user_id)
        if user.get("exists") is not True:
            return False
        global_ban = user.get("global_ban")
        if global_ban is None:
            global_ban = self.get_global_ban(user_id)
        if global_ban.get("banned") is True:
            return False
        current_status = user.get("status")
        current_level = user.get("level")
        if not isinstance(current_status, str) or type(current_level) is not int:
            raise APIError("API response lacks valid status or level")
        return current_status.strip().lower() in allowed_statuses and current_level >= level

    def has_level(self, user_id, status, level=1):
        if not isinstance(status, str) or not status.strip():
            raise ValueError("status must be a non-empty string")
        if type(level) is not int or level < 1:
            raise ValueError("level must be a positive integer")
        result = self._get(
            f"/api/check_level/{self._valid_user_id(user_id)}",
            {"status": status, "level": level},
        )
        if type(result.get("allowed")) is not bool:
            raise APIError("API response lacks an allowed flag")
        return result["allowed"]

    def check_level(self, status, level=1, *, on_denied=None, on_error=None):
        """Stacked check_level decorators use OR across roles (same client).

        For example, tester 2+ OR developer 2+ will grant access.
        Failed/unavailable API checks never execute the protected handler.
        """
        if not isinstance(status, str) or not status.strip():
            raise ValueError("status must be a non-empty string")
        if type(level) is not int or level < 1:
            raise ValueError("level must be a positive integer")

        def decorate(handler):
            # The inner decorator already created the only guard. Attach another
            # acceptable status instead of wrapping it in a second AND-check.
            if getattr(handler, "_mentral_level_client", None) is self:
                handler._mentral_level_requirements.append((status.strip(), level))
                if on_denied is not None:
                    handler._mentral_on_denied = on_denied
                if on_error is not None:
                    handler._mentral_on_error = on_error
                return handler

            @functools.wraps(handler)
            def wrapped(message, *args, **kwargs):
                try:
                    user_id = message.from_user.id
                    allowed = any(
                        self.has_level(user_id, required_status, required_level)
                        for required_status, required_level in wrapped._mentral_level_requirements
                    )
                except APIError as exc:
                    callback = wrapped._mentral_on_error
                    if callback:
                        return callback(message, exc)
                    if self.bot:
                        return self.bot.reply_to(message, "⚠️ Mentral ID недоступен. Попробуйте позже.")
                    raise
                if not allowed:
                    callback = wrapped._mentral_on_denied
                    if callback:
                        return callback(message)
                    if self.bot:
                        return self.bot.reply_to(message, "⛔ Недостаточно прав для этой команды.")
                    raise AccessDenied("User is not permitted")
                return handler(message, *args, **kwargs)

            wrapped._mentral_level_client = self
            wrapped._mentral_level_requirements = [(status.strip(), level)]
            wrapped._mentral_on_denied = on_denied
            wrapped._mentral_on_error = on_error
            return wrapped

        return decorate


    def require_access(self, *, on_denied=None, on_error=None):
        """Decorator requiring the server's general access policy."""
        return self._decorate_permission(self.check_access, on_denied=on_denied, on_error=on_error)

    def _decorate_permission(self, verify, *, on_denied, on_error):
        def decorate(handler):
            @functools.wraps(handler)
            def wrapped(message, *args, **kwargs):
                try:
                    user_id = message.from_user.id
                    allowed = verify(user_id)
                except APIError as exc:
                    if on_error:
                        return on_error(message, exc)
                    if self.bot:
                        return self.bot.reply_to(message, "⚠️ Mentral ID недоступен. Попробуйте позже.")
                    raise
                if not allowed:
                    if on_denied:
                        return on_denied(message)
                    if self.bot:
                        return self.bot.reply_to(message, "⛔ Недостаточно прав для этой команды.")
                    raise AccessDenied("User is not permitted")
                return handler(message, *args, **kwargs)
            return wrapped
        return decorate


# Optional backwards-compatible class name for migrated projects.
MentralID = MentralAPI

# Legacy class aliases for migrating applications.
OpenbotAPI = MentralAPI
OpenbotID = MentralAPI
