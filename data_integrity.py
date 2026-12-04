"""Check the on-disk record contract before templates or routes use any records.

Older fixed-venue records remain valid. Optional newer fields are checked when
present. A broken file is reported to the operator, never silently repaired.
"""
from datetime import date, datetime


def require(condition):
    if not condition:
        raise ValueError("Invalid stored record")


def text(record, key, optional=False):
    if optional and key not in record:
        return
    require(isinstance(record.get(key), str))


def number(record, key, optional=False):
    if optional and key not in record:
        return
    require(type(record.get(key)) is int and record[key] >= 0)


def validate_data(data):
    require(isinstance(data, dict))
    groups = {}
    for name in ("users", "events", "slots", "bookings"):
        require(isinstance(data.get(name), list))
        groups[name] = {}
        for record in data[name]:
            require(isinstance(record, dict))
            text(record, "id")
            require(record["id"] and record["id"] not in groups[name])
            groups[name][record["id"]] = record
    google_subjects = set()
    for user in data["users"]:
        for key in ("name", "email"):
            text(user, key)
        if "google_subject" in user:
            text(user, "google_subject")
            subject = user["google_subject"]
            require(subject.isascii() and 1 <= len(subject) <= 255 and subject not in google_subjects)
            google_subjects.add(subject)
        password_hash = user.get("password_hash")
        if password_hash is None:
            require("password_hash" in user and "google_subject" in user)
        else:
            require(isinstance(password_hash, str) and password_hash.startswith(("scrypt:", "pbkdf2:"))
                    and len(password_hash.split("$")) == 3)
    for event in data["events"]:
        for key in ("owner_id", "title", "description", "location", "date", "start_time", "end_time"):
            text(event, key)
        require(event["owner_id"] in groups["users"])
        date.fromisoformat(event["date"])
        start = datetime.fromisoformat(f"{event['date']}T{event['start_time']}")
        end = datetime.fromisoformat(f"{event['date']}T{event['end_time']}")
        require(start.tzinfo is None and end.tzinfo is None and start < end)
        for key in ("price_cents", "duration", "gap"):
            number(event, key)
        require(event["duration"] > 0 and event.get("status") in ("draft", "published"))
        require(event.get("location_mode", "fixed") in ("fixed", "client"))
        if event.get("location_mode") == "client":
            text(event, "travel_origin")
            number(event, "travel_rate_cents")
            require(event.get("travel_basis") in ("one_way", "round_trip"))
    for slot in data["slots"]:
        text(slot, "event_id")
        require(slot["event_id"] in groups["events"])
        for key in ("starts_at", "ends_at"):
            text(slot, key)
        start, end = (datetime.fromisoformat(slot[k]) for k in ("starts_at", "ends_at"))
        require(start.utcoffset() is not None and end.utcoffset() is not None and start < end)
        require(start.utcoffset().total_seconds() == end.utcoffset().total_seconds() == 0)
    reserved = set()
    for booking in data["bookings"]:
        for key in ("event_id", "slot_id", "name", "email"):
            text(booking, key)
        require(booking["event_id"] in groups["events"] and booking["slot_id"] in groups["slots"])
        require(groups["slots"][booking["slot_id"]]["event_id"] == booking["event_id"])
        require(booking["slot_id"] not in reserved)
        reserved.add(booking["slot_id"])
        number(booking, "price_cents")
        require(booking.get("status", "confirmed") in ("confirmed", "pending_review", "awaiting_client"))
        for key in ("comments", "review_note", "session_location", "resolved_address", "resolved_origin"):
            text(booking, key, optional=True)
        for key in ("base_price_cents", "travel_fee_cents", "quote_revision"):
            number(booking, key, optional=True)
        if "email_notice" in booking:
            notice = booking["email_notice"]
            require(isinstance(notice, dict))
            require(notice.get("state") in ("sending", "sent", "failed", "not_configured"))
            require(notice.get("booking_status") in ("confirmed", "pending_review", "awaiting_client"))
            for key in ("attempt_id", "recipient", "attempted_at"):
                text(notice, key)
            number(notice, "revision")
            for key in ("attempted_at", "updated_at"):
                if key in notice:
                    text(notice, key)
                    require(datetime.fromisoformat(notice[key]).utcoffset() is not None)
        if booking.get("location_mode") == "client":
            for key in ("travel_origin", "municipality", "session_location"):
                text(booking, key)
            for key in ("travel_rate_cents", "distance_tenths", "original_price_cents",
                        "base_price_cents", "travel_fee_cents", "quote_revision"):
                number(booking, key)
            require(type(booking.get("in_free_area")) is bool)
            require(booking.get("travel_basis") in ("one_way", "round_trip"))
