"""Real booking routes and message construction, with SMTP replaced in every test."""
import json
import smtplib
import ssl
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from test_app import app, account, event, book, post
from test_travel import configure_mapping, mobile_event, mobile_booking, review, stored, REVISED
from mailer import SMTPMailer, booking_message
from notifications import notice_state, send_booking_notice
from scripts.configure_email import private_write
from storage import StorageError


@pytest.fixture
def smtp(app, monkeypatch):
    class FakeSMTP:
        messages = []
        operations = []
        failure = None
        on_send = None

        def __init__(self, host, port, timeout):
            assert (host, port, timeout) == ("smtp.gmail.com", 587, 10)
            self.operations.append("connect")

        def ehlo(self):
            self.operations.append("ehlo")

        def starttls(self, context):
            assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
            self.operations.append("tls")
            if self.failure == "tls":
                raise smtplib.SMTPNotSupportedError("private-provider-response")

        def login(self, username, password):
            assert password == "fake-test-credential"
            self.operations.append(("login", username))
            if self.failure == "auth":
                raise smtplib.SMTPAuthenticationError(535, b"private-provider-response")

        def send_message(self, message, from_addr, to_addrs):
            self.operations.append("send")
            if self.on_send:
                type(self).on_send()
            if self.failure == "send":
                raise smtplib.SMTPServerDisconnected("private-provider-response")
            self.messages.append((message, from_addr, to_addrs))
            return {}

        def quit(self):
            self.operations.append("quit")
            if self.failure == "quit":
                raise smtplib.SMTPServerDisconnected("already accepted")

        def close(self):
            self.operations.append("close")

    monkeypatch.setattr("mailer.smtplib.SMTP", FakeSMTP)
    app.extensions["mailer"] = SMTPMailer({"owner@example.test": "fake-test-credential"})
    return FakeSMTP


def age_notice(app):
    with app.extensions["store"].transaction() as data:
        data["bookings"][-1]["email_notice"]["attempted_at"] = (
            datetime.now(timezone.utc) - timedelta(minutes=3)).isoformat()


def test_booking_sends_from_its_photographer_after_commit_without_holding_lock(app, smtp):
    owner = account(app)
    item = event(app, owner)
    visitor = app.test_client()

    def check_committed_booking():
        with ThreadPoolExecutor(max_workers=1) as pool:
            saved = pool.submit(app.extensions["store"].read).result(timeout=1)
        assert len(saved["bookings"]) == 1
        assert saved["bookings"][0]["email_notice"]["state"] == "sending"
    smtp.on_send = check_committed_booking
    result = book(app, visitor, item["id"], comments="PRIVATE NOTE NOT EMAILED")
    assert result.status_code == 200 and b"A booking email was sent" in result.data
    message, sender, recipients = smtp.messages[0]
    assert sender == "owner@example.test" and recipients == ["alex@example.test"]
    assert message["From"].addresses[0].addr_spec == sender
    assert message["Reply-To"].addresses[0].addr_spec == sender
    assert message["To"].addresses[0].addr_spec == recipients[0]
    assert "confirmed" in str(message["Subject"])
    body = message.get_content()
    assert "14:00–14:20" in body and "America/Toronto" in body
    assert "$75.00 CAD" in body and "No payment has been collected" in body
    assert "PRIVATE NOTE NOT EMAILED" not in body
    assert "fake-test-credential" not in message.as_string()
    assert smtp.operations[:5] == ["connect", "ehlo", "tls", "ehlo", ("login", sender)]
    assert notice_state(stored(app)) == "sent"
    visitor.get(f"/confirmation/{stored(app)['id']}")
    assert book(app, visitor, item["id"]).status_code == 409
    assert len(smtp.messages) == 1
    assert b"alex@example.test" not in app.test_client().get(f"/sessions/{item['id']}").data


@pytest.mark.parametrize("failure", ["tls", "auth", "send"])
def test_failed_email_preserves_booking_and_private_errors(app, smtp, caplog, failure):
    owner = account(app)
    item = event(app, owner)
    smtp.failure = failure
    result = book(app, app.test_client(), item["id"])
    assert result.status_code == 200
    assert b"Your booking is saved" in result.data
    assert notice_state(stored(app)) == "failed"
    assert not smtp.messages
    assert "private-provider-response" not in caplog.text
    assert b"private-provider-response" not in result.data
    if failure == "tls":
        assert not any(isinstance(step, tuple) for step in smtp.operations)
    smtp.failure = None
    age_notice(app)
    result = post(owner, f"/bookings/{stored(app)['id']}/email")
    assert result.status_code == 200 and b"accepted by your email provider" in result.data
    assert notice_state(stored(app)) == "sent" and len(smtp.messages) == 1


def test_disconnect_after_acceptance_is_still_sent(app, smtp):
    owner = account(app)
    smtp.failure = "quit"
    item = event(app, owner)
    assert book(app, app.test_client(), item["id"]).status_code == 200
    assert len(smtp.messages) == 1 and notice_state(stored(app)) == "sent"


def test_sender_must_be_authorized_for_this_owner(app, smtp):
    owner = account(app, "different@example.test")
    item = event(app, owner)
    result = book(app, app.test_client(), item["id"])
    assert result.status_code == 200 and b"Your booking is saved" in result.data
    assert notice_state(stored(app)) == "not_configured"
    assert not smtp.messages and not smtp.operations
    assert b"not connected" in owner.get("/dashboard").data


def test_resend_requires_owner_and_csrf_and_throttles_repeats(app, smtp):
    owner = account(app)
    item = event(app, owner)
    book(app, app.test_client(), item["id"])
    route = f"/bookings/{stored(app)['id']}/email"
    assert owner.post(route).status_code == 400
    assert post(app.test_client(), route, follow=False).status_code == 302
    stranger = account(app, "stranger@example.test")
    assert post(stranger, route).status_code == 404
    assert b"Wait a minute" in post(owner, route).data
    assert len(smtp.messages) == 1
    age_notice(app)
    assert post(owner, route).status_code == 200
    assert len(smtp.messages) == 2


def test_mobile_emails_track_review_and_client_approval(app, smtp):
    configure_mapping(app)
    owner = account(app)
    item = mobile_event(app, owner)
    visitor = app.test_client()
    assert mobile_booking(app, visitor, item).status_code == 200
    assert "review pending" in str(smtp.messages[-1][0]["Subject"])
    assert "Your photography session is confirmed." not in smtp.messages[-1][0].get_content()
    assert "$165.00 CAD" in smtp.messages[-1][0].get_content()
    assert review(app, owner, stored(app), client_address=REVISED).status_code == 200
    assert "needs your approval" in str(smtp.messages[-1][0]["Subject"])
    assert "$180.00 CAD" in smtp.messages[-1][0].get_content()
    booking = stored(app)
    result = post(visitor, f"/confirmation/{booking['id']}/respond", {
        "decision": "accept", "quote_revision": str(booking["quote_revision"])})
    assert result.status_code == 200
    assert len(smtp.messages) == 3
    assert "is confirmed" in str(smtp.messages[-1][0]["Subject"])
    assert notice_state(stored(app)) == "sent"


def test_unchanged_review_sends_confirmation_and_declined_quotes_do_not(app, smtp):
    configure_mapping(app)
    owner = account(app)
    item = mobile_event(app, owner)
    visitor = app.test_client()
    mobile_booking(app, visitor, item)
    assert review(app, owner, stored(app)).status_code == 200
    assert len(smtp.messages) == 2 and "is confirmed" in str(smtp.messages[-1][0]["Subject"])
    another = mobile_event(app, owner, start_time="09:00", end_time="12:00")
    mobile_booking(app, visitor, another)
    review(app, owner, stored(app), client_address=REVISED)
    before = len(smtp.messages)
    booking = stored(app)
    post(visitor, f"/confirmation/{booking['id']}/respond", {
        "decision": "decline", "quote_revision": str(booking["quote_revision"])})
    assert len(smtp.messages) == before


@pytest.mark.parametrize("address", ["bad", "<script>@example.test", "@example.test",
    "one@example.test,two@example.test", "Name <one@example.test>",
    "one@example.test\r\nBcc:two@example.test", "one..two@example.test", "é@example.test"])
def test_invalid_recipient_cannot_inject_headers_or_send(app, smtp, address):
    owner = account(app)
    item = event(app, owner)
    assert book(app, app.test_client(), item["id"], email=address).status_code == 400
    assert not smtp.messages and not app.extensions["store"].read()["bookings"]


def test_in_flight_and_already_sent_notices_are_not_sent_twice(app, smtp):
    owner = account(app)
    item = event(app, owner)
    observed = []
    def another_request():
        observed.append(send_booking_notice(app.extensions["store"], app.extensions["mailer"],
                                           stored(app)["id"], app.logger))
    smtp.on_send = another_request
    book(app, app.test_client(), item["id"])
    assert observed == ["busy"]
    assert send_booking_notice(app.extensions["store"], app.extensions["mailer"],
                               stored(app)["id"], app.logger) == "sent"
    assert len(smtp.messages) == 1


def test_delivery_metadata_failure_does_not_undo_successful_booking(app, smtp, monkeypatch):
    owner = account(app)
    item = event(app, owner)
    store = app.extensions["store"]
    original_save = store._save
    saves = []
    def fail_notice_save(data):
        saves.append(True)
        if len(saves) == 2:
            raise StorageError("simulated metadata write failure")
        original_save(data)
    monkeypatch.setattr(store, "_save", fail_notice_save)
    result = book(app, app.test_client(), item["id"])
    assert result.status_code == 200 and len(store.read()["bookings"]) == 1
    assert not smtp.messages and b"Your booking is saved" in result.data


def test_old_bookings_and_changed_contact_can_be_emailed(app, smtp):
    owner = account(app)
    item = event(app, owner)
    book(app, app.test_client(), item["id"])
    booking = stored(app)
    result = post(owner, f"/bookings/{booking['id']}/edit", {
        "name": "New contact", "email": "new@example.test", "comments": "private"})
    assert result.status_code == 200 and notice_state(stored(app)) == "not_sent"
    assert post(owner, f"/bookings/{booking['id']}/email").status_code == 200
    assert smtp.messages[-1][2] == ["new@example.test"]
    assert len(smtp.messages) == 2


def test_private_sender_configuration_and_testing_disable_real_credentials(tmp_path, monkeypatch):
    path = tmp_path / "senders.json"
    private_write(path, {"owner@example.test": "fake-test-credential"})
    assert path.stat().st_mode & 0o777 == 0o600
    monkeypatch.setenv("SMTP_ACCOUNTS_FILE", str(path))
    assert SMTPMailer.from_env().configured_for("owner@example.test")
    assert not SMTPMailer.from_env(enabled=False).configured_for("owner@example.test")
    path.write_text("not valid JSON")
    assert not SMTPMailer.from_env().configured_for("owner@example.test")
