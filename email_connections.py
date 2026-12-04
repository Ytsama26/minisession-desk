"""Photographer-owned sender connections, verification and delivery."""
import hashlib
import hmac
import json
import secrets
import time
from email.message import EmailMessage
from email.headerregistry import Address
from email.utils import formatdate, make_msgid
from pathlib import Path
from uuid import uuid4

from email_transport import EmailSetupError, SMTPTransport, smtp_settings
from email_vault import EmailVault, VaultError
from mailer import EmailDeliveryError, booking_message
from microsoft_mail import MicrosoftMail
from storage import StorageError


def simple_message(email, subject, text):
    message = EmailMessage()
    message["From"] = Address(display_name="MiniSession Desk", addr_spec=email)
    message["To"] = Address(addr_spec=email)
    message["Reply-To"] = Address(addr_spec=email)
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=False)
    message["Message-ID"] = make_msgid()
    message.set_content(text)
    return message


class EmailConnections:
    def __init__(self, store, config, logger):
        self.store, self.logger = store, logger
        path = config.get("EMAIL_CONNECTIONS_PATH") or str(Path(config["DATA_PATH"]).parent / "email-connections.enc")
        self.vault = EmailVault(path, config["SECRET_KEY"])
        self.gmail_only = config.get("EMAIL_SMTP_MODE") == "gmail_only"
        self.smtp = SMTPTransport(enabled=not config["TESTING"])
        self.microsoft = MicrosoftMail(config.get("MS_CLIENT_ID", ""), config.get("MS_CLIENT_SECRET", ""),
                                       config.get("MS_REDIRECT_URI", ""), enabled=not config["TESTING"])
        if not config["TESTING"] and config.get("SMTP_ACCOUNTS_FILE"):
            self._import_legacy(config["SMTP_ACCOUNTS_FILE"])

    def _import_legacy(self, path):
        try:
            if self.vault.read().get("legacy_imported"):
                return
            accounts = json.loads(Path(path).expanduser().read_text())
            users = self.store.read()["users"]
            if not isinstance(accounts, dict):
                raise ValueError()
            with self.vault.transaction() as data:
                for user in users:
                    password = accounts.get(user["email"])
                    if isinstance(password, str) and password and user["id"] not in data["accounts"]:
                        data["accounts"][user["id"]] = {
                            "provider": "gmail", "email": user["email"], "host": "smtp.gmail.com", "port": 587,
                            "username": user["email"], "password": password, "version": uuid4().hex,
                            "connected_at": time.time(), "status": "connected"}
                # A disconnect must not be reversed by importing the old file again.
                data["legacy_imported"] = True
        except (OSError, ValueError, VaultError, StorageError):
            self.logger.warning("Existing email settings could not be migrated. Bookings remain available.")

    def summary(self, owner):
        data = self.vault.read()
        connection = data["accounts"].get(owner["id"], {})
        if connection.get("email") != owner["email"]:
            connection = {}
        pending = data["pending"].get(owner["id"], {})
        return {"connected": connection.get("status") == "connected", "provider": connection.get("provider"),
                "reconnect": connection.get("status") == "reconnect",
                "pending": pending.get("expires", 0) > time.time(),
                "microsoft_ready": self.microsoft.ready, "gmail_only": self.gmail_only}

    def configured_for(self, email):
        try:
            owner = next((u for u in self.store.read()["users"] if u["email"] == email), None)
            return bool(owner and self.summary(owner)["connected"])
        except (StorageError, VaultError):
            return False

    def _limit(self, owner_id, action, seconds=60, maximum=6):
        now = time.time()
        with self.vault.transaction() as data:
            # Keep expired sessions and limits from accumulating forever.
            data["flows"] = {k: v for k, v in data["flows"].items() if v.get("expires", 0) > now}
            data["limits"] = {k: [t for t in v if now - t < 3600] for k, v in data["limits"].items() if v and now - v[-1] < 3600}
            key = owner_id + ":" + action
            attempts = data["limits"].get(key, [])
            if attempts and (now - attempts[-1] < seconds or len(attempts) >= maximum):
                raise EmailSetupError("Please wait before trying again. Too many connection attempts or test emails were requested.")
            data["limits"][key] = attempts + [now]

    def connect_smtp(self, owner, form):
        settings = smtp_settings(form, owner["email"], self.gmail_only)
        self._limit(owner["id"], "connect")
        intent = self._new_intent(owner["id"])
        code, nonce = f"{secrets.randbelow(1000000):06d}", secrets.token_hex(24)
        message = simple_message(owner["email"], "Verify your MiniSession Desk email connection",
            f"Your verification code is {code}.\n\nEnter it on the Connect your email page within 10 minutes. "
            "This authorizes booking emails from your photographer address.\n\n"
            "If you did not request this connection, ignore this message.")
        try:
            self.smtp.send(settings, message)
        except EmailDeliveryError:
            raise EmailSetupError("The verification email could not be sent. Check your provider settings and app password. Your existing connection has not been replaced.") from None
        with self.vault.transaction() as data:
            if data.get("intent", {}).get(owner["id"]) != intent:
                raise EmailSetupError("The connection was cancelled or changed. Start again if needed.")
            data["pending"][owner["id"]] = {"settings": settings, "nonce": nonce,
                "code_hash": hashlib.sha256((nonce + code).encode()).hexdigest(), "attempts": 0,
                "expires": time.time() + 600}

    def verify(self, owner, code):
        error = None
        with self.vault.transaction() as data:
            pending = data["pending"].get(owner["id"])
            if not pending or pending["expires"] <= time.time() or pending["settings"]["email"] != owner["email"]:
                data["pending"].pop(owner["id"], None)
                error = "This verification expired. Connect your email again to request a new code."
            elif pending["attempts"] >= 5:
                data["pending"].pop(owner["id"], None)
                error = "Too many incorrect codes. Connect your email again."
            else:
                pending["attempts"] += 1
                candidate = hashlib.sha256((pending["nonce"] + code.strip()).encode()).hexdigest()
                if not hmac.compare_digest(candidate, pending["code_hash"]):
                    error = "That verification code is incorrect. Check your email and try again."
                else:
                    connection = dict(pending["settings"], status="connected", version=uuid4().hex, connected_at=time.time())
                    data["accounts"][owner["id"]] = connection
                    data["pending"].pop(owner["id"], None)
                    data.setdefault("intent", {})[owner["id"]] = uuid4().hex
                    data["flows"] = {k: v for k, v in data["flows"].items() if v["owner_id"] != owner["id"]}
        if error:
            raise EmailSetupError(error)

    def disconnect(self, owner):
        with self.vault.transaction() as data:
            data.setdefault("intent", {})[owner["id"]] = uuid4().hex
            data["accounts"].pop(owner["id"], None)
            data["pending"].pop(owner["id"], None)
            data["flows"] = {k: v for k, v in data["flows"].items() if v["owner_id"] != owner["id"]}
            data["legacy_imported"] = True

    def _new_intent(self, owner_id):
        intent = uuid4().hex
        with self.vault.transaction() as data:
            data.setdefault("intent", {})[owner_id] = intent
            data["pending"].pop(owner_id, None)
            data["flows"] = {k: v for k, v in data["flows"].items() if v["owner_id"] != owner_id}
        return intent

    def cancel_flows(self, owner_id):
        if not self.vault.path.exists():
            return
        with self.vault.transaction() as data:
            data.setdefault("intent", {})[owner_id] = uuid4().hex
            data["pending"].pop(owner_id, None)
            data["flows"] = {k: v for k, v in data["flows"].items() if v["owner_id"] != owner_id}

    def start_microsoft(self, owner):
        if not self.microsoft.ready:
            raise EmailSetupError("Microsoft sign-in is not activated for this website yet. The site operator must register the application first.")
        self._limit(owner["id"], "microsoft", seconds=10)
        intent = self._new_intent(owner["id"])
        flow = self.microsoft.begin(owner["email"])
        binding = secrets.token_urlsafe(32)
        with self.vault.transaction() as data:
            if data.get("intent", {}).get(owner["id"]) != intent:
                raise EmailSetupError("The connection was cancelled. Start again if needed.")
            data["flows"] = {k: v for k, v in data["flows"].items() if v["owner_id"] != owner["id"]}
            data["flows"][flow["state"]] = {"owner_id": owner["id"], "email": owner["email"],
                "flow": flow, "binding": hashlib.sha256(binding.encode()).hexdigest(), "expires": time.time() + 600, "intent": intent}
        return flow["auth_uri"], binding

    def finish_microsoft(self, response, binding):
        state = response.get("state", "")
        with self.vault.transaction() as data:
            saved = data["flows"].get(state)
            if (not saved or not binding or saved["expires"] < time.time()
                    or not hmac.compare_digest(saved["binding"], hashlib.sha256(binding.encode()).hexdigest())):
                raise EmailSetupError("Microsoft sign-in expired or belongs to another browser. Start again from your dashboard.")
            del data["flows"][state]
        owner = next((u for u in self.store.read()["users"] if u["id"] == saved["owner_id"] and u["email"] == saved["email"]), None)
        if not owner:
            raise EmailSetupError("Your photographer account changed. Sign in and connect again.")
        connection = self.microsoft.finish(saved["flow"], dict(response), owner["email"])
        connection.update(status="connected", version=uuid4().hex, connected_at=time.time())
        with self.vault.transaction() as data:
            if data.get("intent", {}).get(owner["id"]) != saved["intent"]:
                raise EmailSetupError("The connection was cancelled or changed. Start again if needed.")
            data["accounts"][owner["id"]] = connection
            data["pending"].pop(owner["id"], None)

    def _send(self, owner, message):
        try:
            connection = self.vault.read()["accounts"].get(owner["id"])
            if not connection or connection.get("email") != owner["email"] or connection.get("status") != "connected":
                raise EmailDeliveryError("not_configured")
            if connection["provider"] == "microsoft":
                try:
                    updated_cache = self.microsoft.send(connection, message)
                except EmailDeliveryError as error:
                    if str(error) == "reconnect":
                        with self.vault.transaction() as data:
                            current = data["accounts"].get(owner["id"])
                            if current and current["version"] == connection["version"]:
                                current["status"] = "reconnect"
                    raise
                # A disconnect during a send must never recreate saved credentials.
                try:
                    with self.vault.transaction() as data:
                        current = data["accounts"].get(owner["id"])
                        if current and current["version"] == connection["version"]:
                            current["cache"] = updated_cache
                except VaultError:
                    self.logger.warning("Email accepted; refreshed authorization could not be saved.")
            else:
                self.smtp.send(connection, message)
        except VaultError:
            raise EmailDeliveryError("settings_unavailable") from None

    def send_booking(self, booking, event, slot, owner):
        self._send(owner, booking_message(booking, event, slot, owner))

    def send_test(self, owner):
        self._limit(owner["id"], "test")
        self._send(owner, simple_message(owner["email"], "MiniSession Desk email connection test",
            "Your photographer email connection can send messages. Future bookings will send details from this address.\n\n"
            "This is a connection test, not a booking. MiniSession Desk"))
