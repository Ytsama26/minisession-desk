"""Google account login with fake identities and real local JWT verification."""
import json
import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from test_app import app, account, event, post, token
from google_signin import GoogleSignIn, GoogleSignInError
from storage import StorageError


CLIENT_ID = "123456789-test.apps.googleusercontent.com"


@pytest.fixture
def google(app, monkeypatch):
    service = GoogleSignIn(CLIENT_ID, enabled=False)
    # Only flow tests replace verification. Signed JWT tests below use Google's library.
    monkeypatch.setattr(service, "_verify_token", json.loads)
    app.extensions["google_signin"] = service
    return service


def response_values(client, **changes):
    client.get("/login")
    with client.session_transaction() as session:
        claims = {"sub": "google-person-1", "email": "person@gmail.com", "name": "Google Photographer",
                  "email_verified": True, "nonce": session["google_nonce"]}
        csrf = session["csrf_token"]
    claims.update(changes)
    return {"csrf_token": csrf, "credential": json.dumps(claims)}


def test_unconfigured_google_and_other_providers_are_not_shown(app):
    app.extensions["email_service"].gmail_only = True
    guest = app.test_client()
    page = guest.get("/login")
    assert b"g_id_signin" not in page.data and b"accounts.google.com" not in page.data
    assert post(guest, "/auth/google", {"credential": "fake"}).status_code == 404
    owner = account(app)
    settings = owner.get("/settings/email").data
    assert b"gmail-heading" in settings
    for inactive in (b"microsoft-heading", b"smtp-heading", b"unavailable", b"not available"):
        assert inactive not in settings
    privacy = guest.get("/privacy").data
    assert b"Microsoft" not in privacy


def test_configured_google_uses_official_button_and_scoped_csp(app, google):
    guest = app.test_client()
    for path in ("/login", "/register"):
        response = guest.get(path)
        assert b'class="g_id_signin"' in response.data
        assert CLIENT_ID.encode() in response.data
        assert b'data-auto_prompt="false"' in response.data
        assert b"google-signin.js" in response.data
        assert b"phone number" not in response.data and b"Facebook" not in response.data
        policy = response.headers["Content-Security-Policy"]
        assert "https://accounts.google.com/gsi/client" in policy
        assert "unsafe-inline" not in policy and "unsafe-eval" not in policy
        assert response.headers["Cross-Origin-Opener-Policy"] == "same-origin-allow-popups"
    assert "accounts.google.com" not in guest.get("/").headers["Content-Security-Policy"]


def test_new_google_account_and_returning_login_share_one_private_dashboard(app, google):
    client = app.test_client()
    response = client.post("/auth/google", data=response_values(client), follow_redirects=True)
    assert response.status_code == 200 and b"Hello, Google Photographer" in response.data
    data = app.extensions["store"].read()
    assert len(data["users"]) == 1
    owner = data["users"][0]
    assert owner["password_hash"] is None and owner["google_subject"] == "google-person-1"
    assert not app.extensions["email_service"].configured_for(owner["email"])
    item = event(app, client)
    post(client, "/logout")
    again = client.post("/auth/google", data=response_values(client), follow_redirects=True)
    assert again.status_code == 200 and item["title"].encode() in again.data
    assert len(app.extensions["store"].read()["users"]) == 1
    with client.session_transaction() as session:
        assert set(session).issubset({"user_id", "csrf_token"})
    assert "credential" not in json.dumps(app.extensions["store"].read())
    post(client, "/logout")
    assert post(client, "/login", {"email": owner["email"], "password": "fake"}).status_code == 400


def test_existing_account_needs_password_once_before_linking_google(app, google):
    old = account(app, "person@gmail.com")
    item = event(app, old)
    before = app.extensions["store"].read()["users"][0]
    browser = app.test_client()
    result = browser.post("/auth/google", data=response_values(browser), follow_redirects=True)
    assert b"Link your Google account" in result.data
    assert b"Enter its password once" in result.data
    assert b'class="g_id_signin"' not in result.data
    assert browser.get("/dashboard").status_code == 302
    assert app.extensions["store"].read()["users"][0] == before
    assert post(browser, "/login", {"email": before["email"], "password": "wrong"}).status_code == 400
    assert app.extensions["store"].read()["users"][0] == before
    assert post(browser, "/login", {"email": before["email"], "password": "Demonstration-123!"}).status_code == 200
    saved = app.extensions["store"].read()
    assert saved["users"][0]["id"] == before["id"]
    assert saved["users"][0]["password_hash"] == before["password_hash"]
    assert saved["users"][0]["google_subject"] == "google-person-1"
    assert saved["events"][0]["id"] == item["id"]
    post(browser, "/logout")
    result = browser.post("/auth/google", data=response_values(browser), follow_redirects=True)
    assert b"Hello, Demo Photographer" in result.data


@pytest.mark.parametrize("changes", [{"email_verified": False}, {"email_verified": "true"}, {"nonce": "foreign"},
                                     {"sub": ""}, {"sub": "x" * 256}, {"sub": 123}, {"email": "broken"}])
def test_invalid_identity_never_creates_or_signs_in(app, google, changes):
    client = app.test_client()
    result = client.post("/auth/google", data=response_values(client, **changes), follow_redirects=True)
    assert b"could not be verified" in result.data
    assert app.extensions["store"].read()["users"] == []
    assert client.get("/dashboard").status_code == 302


def test_csrf_browser_binding_expiry_and_replay(app, google):
    browser = app.test_client()
    values = response_values(browser)
    stolen_cookie = browser.get_cookie("session").value
    assert browser.post("/auth/google", data=dict(values, csrf_token="foreign")).status_code == 400
    stranger = app.test_client()
    assert stranger.post("/auth/google", data=values).status_code == 400
    assert browser.post("/auth/google", data=values).status_code == 302
    replay = app.test_client()
    replay.set_cookie("session", stolen_cookie)
    result = replay.post("/auth/google", data=values, follow_redirects=True)
    assert b"expired" in result.data
    assert replay.get("/dashboard").status_code == 302
    expired = app.test_client()
    expired_values = response_values(expired, sub="other-person")
    with expired.session_transaction() as session:
        google._nonces[session["google_nonce"]] = time.time() - 1
    result = expired.post("/auth/google", data=expired_values, follow_redirects=True)
    assert b"expired" in result.data and len(app.extensions["store"].read()["users"]) == 1


def test_other_google_subject_cannot_take_existing_linked_account(app, google):
    first = app.test_client()
    first.post("/auth/google", data=response_values(first))
    stranger = app.test_client()
    result = stranger.post("/auth/google", data=response_values(stranger, sub="different-google-person"), follow_redirects=True)
    assert b"already linked" in result.data and stranger.get("/dashboard").status_code == 302
    assert app.extensions["store"].read()["users"][0]["google_subject"] == "google-person-1"


def test_changed_google_email_does_not_silently_change_sender(app, google):
    client = app.test_client()
    client.post("/auth/google", data=response_values(client))
    post(client, "/logout")
    result = client.post("/auth/google", data=response_values(client, email="changed@gmail.com"), follow_redirects=True)
    assert b"address has changed" in result.data
    assert app.extensions["store"].read()["users"][0]["email"] == "person@gmail.com"


def test_pending_link_expires_and_cannot_link_another_password_account(app, google):
    account(app, "person@gmail.com")
    account(app, "another@example.test")
    client = app.test_client()
    client.post("/auth/google", data=response_values(client))
    assert post(client, "/login", {"email": "another@example.test", "password": "Demonstration-123!"}).status_code == 200
    assert all("google_subject" not in u for u in app.extensions["store"].read()["users"])
    post(client, "/logout")
    client.post("/auth/google", data=response_values(client))
    with client.session_transaction() as session:
        pending = dict(session["google_pending"], expires=time.time() - 1)
        session["google_pending"] = pending
    post(client, "/login", {"email": "person@gmail.com", "password": "Demonstration-123!"})
    assert all("google_subject" not in u for u in app.extensions["store"].read()["users"])


def test_passwordless_and_duplicate_subject_records_are_validated(app):
    account(app)
    store = app.extensions["store"]
    with pytest.raises(StorageError):
        with store.transaction() as data:
            data["users"][0]["password_hash"] = None
    account(app, "other@example.test")
    with pytest.raises(StorageError):
        with store.transaction() as data:
            for user in data["users"]:
                user["google_subject"] = "duplicate-subject"


@pytest.fixture(scope="module")
def signing_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.mark.parametrize("problem", [None, "audience", "issuer", "expired", "signature", "nonce"])
def test_google_library_checks_real_jwt_signature_and_claims(monkeypatch, signing_key, problem):
    service = GoogleSignIn(CLIENT_ID, enabled=True)
    nonce = service.issue_nonce()
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": CLIENT_ID, "iat": now - 10, "exp": now + 600,
              "sub": "verified-subject", "nonce": nonce, "email_verified": True, "email": "person@gmail.com"}
    if problem == "audience": claims["aud"] = "another-client"
    if problem == "issuer": claims["iss"] = "https://foreign.example.test"
    if problem == "expired": claims.update(iat=now - 1200, exp=now - 600)
    if problem == "nonce": claims["nonce"] = "other-browser"
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048) if problem == "signature" else signing_key
    token_value = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-key"})
    public_key = signing_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()

    def certificates(url, method="GET", **kwargs):
        assert url == "https://www.googleapis.com/oauth2/v1/certs"
        return SimpleNamespace(status=200, data=json.dumps({"test-key": public_key}).encode())

    monkeypatch.setattr(service, "_request_certificates", certificates)
    if problem:
        with pytest.raises(GoogleSignInError):
            service.verify(token_value, nonce)
    else:
        assert service.verify(token_value, nonce)["subject"] == "verified-subject"


def test_google_network_disabled_in_test_mode():
    service = GoogleSignIn(CLIENT_ID, enabled=False)
    with pytest.raises(GoogleSignInError):
        service._request_certificates("https://www.googleapis.com/oauth2/v1/certs")
