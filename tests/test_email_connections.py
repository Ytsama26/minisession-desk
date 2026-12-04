"""Account isolation, credential storage and provider flows; no live mail or APIs."""
import json
import os
import re
import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import uuid4

import pytest

from test_app import app, account, book, event, post, token
from email_connections import EmailConnections, simple_message
from email_transport import EmailSetupError, SMTPTransport, public_socket, smtp_settings
from email_vault import EmailVault, VaultError
from mailer import EmailDeliveryError
from microsoft_mail import MicrosoftMail, NoRedirect, SCOPES


GMAIL = {"provider": "gmail", "smtp_password": "abcd efgh ijkl mnop"}
HTTPS = "https://localhost"
CALLBACK = "/settings/email/microsoft/callback"


@pytest.fixture
def sender(app, monkeypatch):
    service = app.extensions["email_service"]
    messages = []

    def send(settings, message):
        # Sending must not hold either the data or credential file lock.
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(service.vault.read).result(timeout=1)
            pool.submit(app.extensions["store"].read).result(timeout=1)
        messages.append((dict(settings), message))

    monkeypatch.setattr(service.smtp, "send", send)
    service.messages = messages
    return service


def user(app, index=0):
    return app.extensions["store"].read()["users"][index]


def code(sender):
    return re.search(r"code is ([0-9]{6})", sender.messages[-1][1].get_content())[1]


def connected(app, client, sender):
    assert post(client, "/settings/email", GMAIL).status_code == 200
    assert post(client, "/settings/email", {"action": "verify", "verification_code": code(sender)}).status_code == 200


def test_private_page_csrf_and_no_credentials_in_responses(app, sender):
    guest = app.test_client()
    assert guest.get("/settings/email").status_code == 302
    assert post(guest, "/settings/email", GMAIL, follow=False).status_code == 302
    owner = account(app)
    assert owner.post("/settings/email", data=GMAIL).status_code == 400
    response = post(owner, "/settings/email", GMAIL)
    assert response.status_code == 200
    assert b"Check your inbox" in response.data
    assert b"abcdefghijklmnop" not in response.data and b"abcd efgh" not in response.data
    assert code(sender).encode() not in response.data
    with owner.session_transaction() as session:
        assert "password" not in json.dumps(dict(session))
        assert code(sender) not in json.dumps(dict(session))
    assert response.headers["Cache-Control"] == "no-store"


def test_connect_verify_send_booking_and_disconnect_are_owner_scoped(app, sender):
    owner = account(app)
    other = account(app, "other@example.test")
    connected(app, owner, sender)
    assert sender.configured_for(user(app)["email"])
    assert not sender.configured_for(user(app, 1)["email"])
    assert sender.messages[0][1]["To"].addresses[0].addr_spec == user(app)["email"]
    # Supplied owner IDs and arbitrary recipients have no effect.
    response = post(other, "/settings/email", {"action": "disconnect", "owner_id": user(app)["id"]})
    assert response.status_code == 200 and sender.configured_for(user(app)["email"])
    post(owner, "/settings/email", {"action": "test", "recipient": "stranger@example.test"})
    assert sender.messages[-1][1]["To"].addresses[0].addr_spec == user(app)["email"]
    item = event(app, owner)
    receipt = book(app, app.test_client(), item["id"])
    assert b"A booking email was sent" in receipt.data
    settings, message = sender.messages[-1]
    assert settings["email"] == user(app)["email"]
    assert message["To"].addresses[0].addr_spec == "alex@example.test"
    assert b"abcdefghijklmnop" not in sender.vault.path.read_bytes()
    assert "abcdefghijklmnop" not in json.dumps(app.extensions["store"].read())
    post(owner, "/settings/email", {"action": "disconnect"})
    assert not sender.configured_for(user(app)["email"])
    assert sender.vault.read()["accounts"] == {}
    assert len(app.extensions["store"].read()["bookings"]) == 1


def test_wrong_codes_are_limited_and_expiry_cannot_connect(app, sender):
    owner = account(app)
    post(owner, "/settings/email", GMAIL)
    right = code(sender)
    wrong = "111111" if right != "111111" else "222222"
    for _ in range(5):
        assert post(owner, "/settings/email", {"action": "verify", "verification_code": wrong}).status_code == 400
    assert post(owner, "/settings/email", {"action": "verify", "verification_code": right}).status_code == 400
    assert not sender.configured_for(user(app)["email"])
    with sender.vault.transaction() as data:
        data["limits"] = {}
    post(owner, "/settings/email", GMAIL)
    with sender.vault.transaction() as data:
        data["pending"][user(app)["id"]]["expires"] = time.time() - 1
    assert post(owner, "/settings/email", {"action": "verify", "verification_code": code(sender)}).status_code == 400
    assert not sender.configured_for(user(app)["email"])


def test_one_photographer_cannot_verify_another_connection(app, sender):
    owner = account(app)
    other = account(app, "other@example.test")
    post(owner, "/settings/email", GMAIL)
    response = post(other, "/settings/email", {"action": "verify", "verification_code": code(sender)})
    assert response.status_code == 400
    assert sender.vault.read()["accounts"] == {}
    assert user(app)["id"] in sender.vault.read()["pending"]


def test_failed_replacement_preserves_existing_connection_and_redacts_error(app, sender, monkeypatch, caplog):
    owner = account(app)
    connected(app, owner, sender)
    before = sender.vault.read()["accounts"]
    with sender.vault.transaction() as data:
        data["limits"] = {}

    def fail(*args):
        raise EmailDeliveryError("private-provider-password-detail")

    monkeypatch.setattr(sender.smtp, "send", fail)
    response = post(owner, "/settings/email", GMAIL)
    assert response.status_code == 400 and b"has not been replaced" in response.data
    assert b"private-provider" not in response.data and "private-provider" not in caplog.text
    assert sender.vault.read()["accounts"] == before


def test_connect_and_test_rate_limits_survive_restart(app, sender):
    owner = account(app)
    connected(app, owner, sender)
    assert post(owner, "/settings/email", GMAIL).status_code == 400
    assert post(owner, "/settings/email", {"action": "test"}).status_code == 200
    assert post(owner, "/settings/email", {"action": "test"}).status_code == 400
    restarted = EmailConnections(app.extensions["store"], app.config, app.logger)
    with pytest.raises(EmailSetupError, match="wait"):
        restarted.send_test(user(app))


def test_free_host_rejects_custom_smtp_on_server(app, sender):
    sender.gmail_only = True
    owner = account(app)
    form = {"provider": "smtp", "smtp_host": "smtp.example.test", "smtp_port": "587", "smtp_password": "secret"}
    response = post(owner, "/settings/email", form)
    assert response.status_code == 400 and b"Gmail SMTP only" in response.data
    assert not sender.messages and not sender.vault.path.exists()
    assert b'name="smtp_host"' not in response.data


def test_testing_never_sends_mail_by_default(app):
    account(app)
    service = app.extensions["email_service"]
    with pytest.raises(EmailDeliveryError, match="network_disabled"):
        service.smtp.send(smtp_settings(GMAIL, user(app)["email"]), simple_message(user(app)["email"], "Test", "Body"))
    assert not service.microsoft.enabled


def test_legacy_migration_encrypted_and_disconnect_not_reimported(app, tmp_path):
    account(app)
    legacy = tmp_path / "old.json"
    legacy.write_text(json.dumps({user(app)["email"]: "private-legacy-password"}))
    config = dict(app.config, TESTING=False, SMTP_ACCOUNTS_FILE=str(legacy))
    migrated = EmailConnections(app.extensions["store"], config, app.logger)
    assert migrated.configured_for(user(app)["email"])
    assert b"private-legacy-password" not in migrated.vault.path.read_bytes()
    migrated.disconnect(user(app))
    restarted = EmailConnections(app.extensions["store"], config, app.logger)
    assert not restarted.configured_for(user(app)["email"])


def test_vault_key_change_and_corruption_never_reset_existing_data(tmp_path):
    path = tmp_path / "private" / "connections.enc"
    vault = EmailVault(path, "one-key")
    with vault.transaction() as data:
        data["accounts"]["owner"] = {"password": "secret-value"}
    saved = path.read_bytes()
    assert b"secret-value" not in saved
    assert os.stat(path).st_mode & 0o777 == 0o600
    with pytest.raises(VaultError):
        EmailVault(path, "changed-key").read()
    assert path.read_bytes() == saved
    path.write_bytes(b"broken")
    with pytest.raises(VaultError):
        with vault.transaction():
            pass
    assert path.read_bytes() == b"broken"


def test_unreadable_connections_do_not_block_bookings(app, sender):
    owner = account(app)
    item = event(app, owner)
    sender.vault.path.write_bytes(b"corrupt")
    assert owner.get("/settings/email").status_code == 400
    result = book(app, app.test_client(), item["id"])
    assert result.status_code == 200
    assert len(app.extensions["store"].read()["bookings"]) == 1


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "[::1]", "https://smtp.example.test", "a.example.test/path", "a.example.test\r\nHeader: bad", "smtp.office365.com"])
def test_bad_or_microsoft_smtp_hosts_rejected(host):
    with pytest.raises(EmailSetupError):
        smtp_settings({"provider": "smtp", "smtp_host": host, "smtp_password": "secret"}, "owner@example.test")


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.1", "169.254.169.254", "::1", "fc00::1", "224.0.0.1", "100.64.0.1"])
def test_dns_private_addresses_rejected_before_socket(monkeypatch, address):
    # Even a mix of public and private results must be rejected.
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 587)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 587))])
    monkeypatch.setattr(socket, "socket", lambda *a: pytest.fail("must not open socket"))
    with pytest.raises(OSError, match="public"):
        public_socket("smtp.example.test", 587, 10)


def test_public_connection_pins_resolved_address(monkeypatch):
    calls = []
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 587))])
    connection = SimpleNamespace(settimeout=lambda n: calls.append(n), connect=lambda a: calls.append(a))
    monkeypatch.setattr(socket, "socket", lambda *a: connection)
    assert public_socket("smtp.example.test", 587, 10) is connection
    assert calls == [10, ("8.8.8.8", 587)]


@pytest.mark.parametrize("port", [465, 587])
def test_smtp_uses_verified_tls_and_exact_envelope(monkeypatch, port):
    operations = []

    def check(context):
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname

    class SMTP:
        def __init__(self, host, number, timeout, context=None):
            assert (host, number, timeout) == ("smtp.example.test", port, 10)
            if port == 465:
                check(context)
                operations.append("tls")

        def ehlo(self):
            pass

        def starttls(self, context):
            check(context)
            operations.append("tls")

        def login(self, username, password):
            assert operations == ["tls"]
            operations.append("login")

        def send_message(self, message, from_addr, to_addrs):
            assert from_addr == "owner@example.test" and to_addrs == ["owner@example.test"]
            operations.append("send")
            return {}

        def quit(self):
            raise OSError("closed after acceptance")

        def close(self):
            pass

    monkeypatch.setattr("email_transport.PublicSMTP", SMTP)
    monkeypatch.setattr("email_transport.PublicSMTPSSL", SMTP)
    settings = smtp_settings({"provider": "smtp", "smtp_host": "smtp.example.test", "smtp_port": str(port), "smtp_password": "secret"}, "owner@example.test")
    SMTPTransport().send(settings, simple_message("owner@example.test", "Test", "Body"))
    assert operations == ["tls", "login", "send"]


@pytest.fixture
def microsoft(sender):
    class FakeMicrosoft:
        ready = True
        redirect_uri = HTTPS + CALLBACK
        completed = 0
        fail = False
        on_finish = None

        def begin(self, email):
            return {"state": uuid4().hex, "auth_uri": "https://login.microsoftonline.com/authorize", "nonce": "private-nonce"}

        def finish(self, flow, response, expected_email):
            assert response["state"] == flow["state"]
            self.completed += 1
            if self.on_finish:
                self.on_finish()
            if self.fail:
                raise EmailSetupError("Denied consent or wrong mailbox")
            return {"provider": "microsoft", "email": expected_email, "cache": "private-tokens", "account_id": "account-id"}

        def send(self, connection, message):
            return "refreshed-private-tokens"

    sender.microsoft = FakeMicrosoft()
    return sender.microsoft


def oauth_start(app, owner, sender):
    response = owner.post("/settings/email/microsoft", data={"csrf_token": token(owner)}, base_url=HTTPS)
    assert response.status_code == 302 and response.location.startswith("https://login.microsoftonline.com/")
    cookie = response.headers["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=None" in cookie
    assert f"Path={CALLBACK}" in cookie
    return next(iter(sender.vault.read()["flows"]))


def test_microsoft_callback_can_finish_without_flask_session_and_reject_replay(app, sender, microsoft):
    owner = account(app)
    state = oauth_start(app, owner, sender)
    owner.delete_cookie("session")  # SameSite=Lax is absent on Microsoft's external POST.
    response = owner.post(CALLBACK, data={"state": state, "code": "private-auth-code"}, base_url=HTTPS)
    assert response.status_code == 303 and "connected" in response.location
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert all(not c.startswith("session=") for c in response.headers.getlist("Set-Cookie"))
    assert sender.configured_for(user(app)["email"])
    assert b"private-tokens" not in sender.vault.path.read_bytes()
    assert b"private-auth-code" not in response.data
    replay = owner.post(CALLBACK, data={"state": state, "code": "private-auth-code"}, base_url=HTTPS)
    assert "failed" in replay.location and microsoft.completed == 1


@pytest.mark.parametrize("problem", ["no_cookie", "wrong_cookie", "wrong_state", "expired", "denied", "logout", "disconnect"])
def test_microsoft_rejects_unbound_expired_cancelled_or_denied_flows(app, sender, microsoft, problem):
    owner = account(app)
    state = oauth_start(app, owner, sender)
    if problem == "no_cookie":
        owner.delete_cookie("email_oauth", path=CALLBACK)
    elif problem == "wrong_cookie":
        owner.set_cookie("email_oauth", "another-browser", path=CALLBACK)
    elif problem == "wrong_state":
        state = "foreign-state"
    elif problem == "expired":
        with sender.vault.transaction() as data:
            data["flows"][state]["expires"] = time.time() - 1
    elif problem == "denied":
        microsoft.fail = True
    elif problem == "logout":
        post(owner, "/logout")
    elif problem == "disconnect":
        post(owner, "/settings/email", {"action": "disconnect"})
    response = owner.post(CALLBACK, data={"state": state, "code": "fake-code"}, base_url=HTTPS)
    assert "failed" in response.location
    assert not sender.configured_for(user(app)["email"])


@pytest.mark.parametrize("cancel", ["disconnect", "logout"])
def test_cancel_during_oauth_exchange_cannot_restore_connection(app, sender, microsoft, cancel):
    owner = account(app)
    state = oauth_start(app, owner, sender)
    microsoft.on_finish = lambda: (sender.disconnect(user(app)) if cancel == "disconnect" else sender.cancel_flows(user(app)["id"]))
    response = owner.post(CALLBACK, data={"state": state}, base_url=HTTPS)
    assert "failed" in response.location and not sender.configured_for(user(app)["email"])


def test_refresh_during_disconnect_does_not_resurrect_tokens(app, sender, microsoft, monkeypatch):
    owner = account(app)
    state = oauth_start(app, owner, sender)
    owner.post(CALLBACK, data={"state": state}, base_url=HTTPS)

    def send(connection, message):
        sender.disconnect(user(app))
        return "new-tokens"

    monkeypatch.setattr(microsoft, "send", send)
    sender.send_test(user(app))
    assert sender.vault.read()["accounts"] == {}


def test_microsoft_expired_permission_requires_reconnect(app, sender, microsoft, monkeypatch):
    owner = account(app)
    state = oauth_start(app, owner, sender)
    owner.post(CALLBACK, data={"state": state}, base_url=HTTPS)

    def fail(*args):
        raise EmailDeliveryError("reconnect")

    monkeypatch.setattr(microsoft, "send", fail)
    with pytest.raises(EmailDeliveryError):
        sender.send_test(user(app))
    assert sender.summary(user(app))["reconnect"]
    assert not sender.configured_for(user(app)["email"])


def test_microsoft_requires_operator_registration_and_https(app, sender):
    owner = account(app)
    response = post(owner, "/settings/email/microsoft")
    assert b"HTTPS callback" in response.data and not sender.vault.path.exists()
    assert owner.post("/settings/email/microsoft", base_url=HTTPS).status_code == 400
    page = owner.get("/settings/email")
    assert b"Microsoft connection unavailable" not in page.data
    assert b"Connect with Microsoft" not in page.data


def test_real_microsoft_adapter_requests_minimal_scopes_and_checks_mailbox(monkeypatch):
    provider = MicrosoftMail("id", "secret", HTTPS + CALLBACK)
    requests = []

    class Client:
        def initiate_auth_code_flow(self, **kwargs):
            requests.append(kwargs)
            return {"state": "state", "auth_uri": "https://login.microsoftonline.com/authorize"}

        def acquire_token_by_auth_code_flow(self, flow, response):
            return {"access_token": "private-access-token"}

        def get_accounts(self):
            return [{"home_account_id": "one-account"}]

    monkeypatch.setattr(provider, "_client", lambda cache: Client())
    flow = provider.begin("owner@example.test")
    assert requests[0]["scopes"] == SCOPES == ["User.Read", "Mail.Send"]
    assert requests[0]["response_mode"] == "form_post"
    monkeypatch.setattr(provider, "_graph", lambda *a: {"mail": "wrong@example.test"})
    with pytest.raises(EmailSetupError, match="same email"):
        provider.finish(flow, {"state": "state"}, "owner@example.test")
    monkeypatch.setattr(provider, "_graph", lambda *a: {"mail": "OWNER@example.test"})
    assert provider.finish(flow, {"state": "state"}, "owner@example.test")["email"] == "owner@example.test"


def test_graph_message_uses_connected_mailbox_and_no_inbox_access(monkeypatch):
    provider = MicrosoftMail("id", "secret", HTTPS + CALLBACK)
    calls = []

    class Client:
        def get_accounts(self):
            return [{"home_account_id": "one-account"}]

        def acquire_token_silent(self, scopes, account):
            assert scopes == SCOPES and account["home_account_id"] == "one-account"
            return {"access_token": "private-token"}

    monkeypatch.setattr(provider, "_client", lambda cache: Client())
    monkeypatch.setattr(provider, "_graph", lambda *a: calls.append(a))
    message = simple_message("owner@example.test", "Subject", "Details")
    provider.send({"cache": "{}", "account_id": "one-account", "email": "owner@example.test"}, message)
    endpoint, secret, payload = calls[0]
    assert endpoint == "me/sendMail" and secret == "private-token"
    assert payload["message"]["toRecipients"] == [{"emailAddress": {"address": "owner@example.test"}}]
    assert "from" not in payload["message"]
    assert NoRedirect().redirect_request(None, None, 302, None, {}, "https://foreign.example.test") is None
