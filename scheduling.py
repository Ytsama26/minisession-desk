"""One photographer cannot accept overlapping sessions, even across events."""
import re
from datetime import datetime, timedelta, timezone

from validation import ValidationError, to_utc


def overlaps(first, first_event, second, second_event):
    # A gap belongs after its appointment. Touching interval boundaries are OK.
    a_start, a_end = (datetime.fromisoformat(first[key]) for key in ("starts_at", "ends_at"))
    b_start, b_end = (datetime.fromisoformat(second[key]) for key in ("starts_at", "ends_at"))
    return (a_start < b_end + timedelta(minutes=second_event["gap"])
            and b_start < a_end + timedelta(minutes=first_event["gap"]))


def owner_conflict(data, slot, event):
    events = {e["id"]: e for e in data["events"]}
    booked_ids = {b["slot_id"] for b in data["bookings"]}
    return any(
        other["id"] != slot["id"] and other["id"] in booked_ids
        and events[other["event_id"]]["owner_id"] == event["owner_id"]
        and overlaps(slot, event, other, events[other["event_id"]])
        for other in data["slots"]
    )


def revised_slot(data, event, start_time, slot_id=None):
    if not re.fullmatch(r"[0-9]{2}:[0-9]{2}", start_time):
        raise ValidationError("Enter a valid start time in Montréal time.")
    try:
        start = datetime.fromisoformat(f"{event['date']}T{start_time}")
    except ValueError:
        raise ValidationError("Enter a valid start time in Montréal time.") from None
    end = start + timedelta(minutes=event["duration"])
    lower = datetime.fromisoformat(f"{event['date']}T{event['start_time']}")
    upper = datetime.fromisoformat(f"{event['date']}T{event['end_time']}")
    if start < lower or end > upper:
        raise ValidationError("The full session must fit within this event's hours.")
    if to_utc(start) <= datetime.now(timezone.utc):
        raise ValidationError("Choose a future time.")
    slot = {"id": slot_id, "event_id": event["id"], "starts_at": to_utc(start).isoformat(),
            "ends_at": to_utc(end).isoformat()}
    siblings = [s for s in data["slots"] if s["event_id"] == event["id"] and s["id"] != slot_id]
    if len(siblings) >= 48:
        raise ValidationError("An event can contain at most 48 slots.")
    if any(overlaps(slot, event, other, event) for other in siblings):
        raise ValidationError("This time overlaps another slot or its required gap.")
    if owner_conflict(data, slot, event):
        raise ValidationError("You already have a reservation during this time or its required gap.")
    return slot
