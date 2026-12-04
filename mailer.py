"""Transactional mail from an explicitly authorized photographer account.

Credentials live outside the checkout and booking data. Tests disable real SMTP.
"""
import json
import os
import smtplib
import ssl
from datetime import datetime
from email.headerregistry import Address
from email.errors import HeaderParseError
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

from validation import EVENT_ZONE


class EmailDeliveryError(Exception):
    """A safe error code, never an SMTP response containing private information."""


def mailbox(value):
    """Accept one plain ASCII mailbox, never a list or injected mail headers."""
    if not isinstance(value, str) or not value.isascii() or any(c.isspace() for c in value):
        raise ValueError("Invalid mailbox")
    try:
        address = Address(addr_spec=value)
    except (ValueError, HeaderParseError):
        raise ValueError("Invalid mailbox") from None
    if not address.username or "." not in address.domain or address.addr_spec != value:
        raise ValueError("Invalid mailbox")
    return address


def booking_message(booking, event, slot, owner):
    sender, recipient = mailbox(owner["email"]), mailbox(booking["email"])
    status = booking.get("status", "confirmed")
    subjects = {"confirmed": "Your photography session is confirmed",
                "pending_review": "Booking request received — location review pending",
                "awaiting_client": "Your photography quote needs your approval"}
    explanations = {
        "confirmed": "Your photography session is confirmed.",
        "pending_review": "Your time slot is held. Your photographer must review the location and travel time before confirming your session.",
        "awaiting_client": "Your photographer updated the address or price. Your session is not confirmed until you accept the revised quote on your original booking page in the browser you used to book. If that page is unavailable, reply to your photographer.",
    }
    start = datetime.fromisoformat(slot["starts_at"]).astimezone(EVENT_ZONE)
    end = datetime.fromisoformat(slot["ends_at"]).astimezone(EVENT_ZONE)
    money = lambda cents: f"${cents / 100:,.2f} CAD"
    lines = [f"Hello {booking['name']},", "", explanations[status], "",
             f"Photographer: {owner['name']}", f"Session: {event['title']}",
             f"Date: {start:%A, %B %d, %Y}",
             f"Time: {start:%H:%M}–{end:%H:%M} (Montréal, America/Toronto)",
             f"Location: {booking.get('session_location', event['location'])}",
             f"Session price: {money(booking.get('base_price_cents', booking['price_cents']))}"]
    if booking.get("location_mode") == "client":
        lines.append(f"Travel: {money(booking['travel_fee_cents'])}")
    label = "Total" if status == "confirmed" else "Quoted total"
    lines.extend([f"{label}: {money(booking['price_cents'])}", "No payment has been collected.",
                  f"Booking reference: {booking['id']}"])
    if booking.get("review_note"):
        lines.extend(["", "From your photographer:", booking["review_note"]])
    lines.extend(["", "Keep your original booking page open to check the current status.",
                  f"For questions or cancellation, reply to {owner['email']}.", "", "MiniSession Desk"])
    message = EmailMessage()
    message["From"] = Address(display_name="MiniSession Desk", addr_spec=str(sender))
    message["To"] = recipient
    message["Reply-To"] = sender
    message["Subject"] = subjects[status]
    message["Date"] = formatdate(localtime=False)
    message["Message-ID"] = make_msgid(domain=sender.domain)
    message.set_content("\n".join(lines))
    return message


class SMTPMailer:
    def __init__(self, accounts=None, host="smtp.gmail.com", port=587, timeout=10):
        self._accounts = dict(accounts or {})
        self.host, self.port, self.timeout = host, port, timeout

    @classmethod
    def from_env(cls, enabled=True):
        if not enabled or not os.environ.get("SMTP_ACCOUNTS_FILE"):
            return cls()
        try:
            path = Path(os.environ["SMTP_ACCOUNTS_FILE"]).expanduser()
            accounts = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(accounts, dict):
                raise ValueError("Invalid sender configuration")
            for address, password in accounts.items():
                mailbox(address)
                if not isinstance(password, str) or not password:
                    raise ValueError("Invalid sender configuration")
            port = int(os.environ.get("SMTP_PORT", "587"))
            if not 1 <= port <= 65535:
                raise ValueError("Invalid SMTP port")
            return cls(accounts, os.environ.get("SMTP_HOST", "smtp.gmail.com"), port)
        except (OSError, ValueError):
            # A missing/bad private configuration must not take booking offline.
            return cls()

    def configured_for(self, email):
        return bool(self._accounts.get(email))

    def send_booking(self, booking, event, slot, owner):
        sender = owner["email"]
        if not self.configured_for(sender):
            raise EmailDeliveryError("not_configured")
        connection = None
        try:
            message = booking_message(booking, event, slot, owner)
            connection = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
            connection.ehlo()
            connection.starttls(context=ssl.create_default_context())
            connection.ehlo()
            connection.login(sender, self._accounts[sender])
            refused = connection.send_message(message, from_addr=sender, to_addrs=[booking["email"]])
            if refused:
                raise EmailDeliveryError("failed")
        except (smtplib.SMTPException, OSError, ValueError):
            # Do not expose authentication responses, addresses, or message content.
            raise EmailDeliveryError("failed") from None
        finally:
            if connection is not None:
                try:
                    connection.quit()
                except (smtplib.SMTPException, OSError):
                    # A disconnect after DATA was accepted does not undo delivery.
                    try:
                        connection.close()
                    except OSError:
                        pass
