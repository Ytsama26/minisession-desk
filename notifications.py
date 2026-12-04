"""Persist mail outcomes separately from the already-saved booking.

The short store transactions never hold the JSON lock during network calls.
There is no automatic retry: ambiguous SMTP failures need a deliberate resend.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from mailer import EmailDeliveryError
from storage import StorageError


def notice_state(booking):
    notice = booking.get("email_notice", {})
    if (notice.get("recipient") != booking["email"] or
            notice.get("booking_status") != booking.get("status", "confirmed") or
            notice.get("revision") != booking.get("quote_revision", 0)):
        return "not_sent"
    return notice.get("state", "not_sent")


def send_booking_notice(store, mailer, booking_id, logger, force=False):
    try:
        now = datetime.now(timezone.utc)
        with store.transaction() as data:
            booking = next((b for b in data["bookings"] if b["id"] == booking_id), None)
            if booking is None:
                return "missing"
            previous = booking.get("email_notice", {})
            attempted = datetime.fromisoformat(previous["attempted_at"]) if previous.get("attempted_at") else None
            # A short lease prevents overlapping sends; a manual resend has a cooldown.
            if attempted and now - attempted < timedelta(seconds=120 if previous.get("state") == "sending" else 60):
                if previous.get("state") == "sending" or (force and previous.get("state") != "not_configured"):
                    return "busy"
            if notice_state(booking) == "sent" and not force:
                return "sent"
            event = next(e for e in data["events"] if e["id"] == booking["event_id"])
            slot = next(s for s in data["slots"] if s["id"] == booking["slot_id"])
            owner = next(u for u in data["users"] if u["id"] == event["owner_id"])
            attempt = uuid4().hex
            configured = mailer.configured_for(owner["email"])
            booking["email_notice"] = {"state": "sending" if configured else "not_configured",
                "attempt_id": attempt, "recipient": booking["email"],
                "booking_status": booking.get("status", "confirmed"),
                "revision": booking.get("quote_revision", 0), "attempted_at": now.isoformat()}
        if not configured:
            return "not_configured"
        try:
            mailer.send_booking(booking, event, slot, owner)
            state = "sent"
        except EmailDeliveryError:
            state = "failed"
            logger.warning("Booking email delivery could not be confirmed; booking retained.")
        with store.transaction() as data:
            live = next((b for b in data["bookings"] if b["id"] == booking_id), None)
            if live and live.get("email_notice", {}).get("attempt_id") == attempt:
                live["email_notice"].update(state=state, updated_at=datetime.now(timezone.utc).isoformat())
        return state
    except StorageError:
        logger.error("Could not record booking email status; original booking retained.")
        return "unknown"
