"""Server-side validation. Browser checks improve usability but are not trusted."""
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

EVENT_ZONE = ZoneInfo("America/Toronto")
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class ValidationError(Exception):
    pass


def text_field(form, key, label, maximum=120):
    value = form.get(key, "").strip()
    if not value:
        raise ValidationError(f"{label} is required.")
    if len(value) > maximum:
        raise ValidationError(f"{label} must be {maximum} characters or fewer.")
    return value


def email_field(form):
    value = text_field(form, "email", "Email", 254).lower()
    if not EMAIL_PATTERN.fullmatch(value):
        raise ValidationError("Enter a valid email address, such as name@example.com.")
    return value


def event_details(form):
    title = text_field(form, "title", "Title", 80)
    location = text_field(form, "location", "Location", 120)
    description = form.get("description", "").strip()
    if len(description) > 800:
        raise ValidationError("Description must be 800 characters or fewer.")
    price_text = form.get("price", "").strip()
    if not re.fullmatch(r"\d{1,4}(?:\.\d{1,2})?", price_text):
        raise ValidationError("Price must be between $0 and $9,999.99, with at most two decimals.")
    try:
        cents = int(Decimal(price_text) * 100)
    except (InvalidOperation, ValueError):
        raise ValidationError("Enter a valid price.")
    status = form.get("status", "draft")
    if status not in ("draft", "published"):
        raise ValidationError("Choose Draft or Published.")
    return {"title": title, "location": location, "description": description,
            "price_cents": cents, "status": status, "timezone": "America/Toronto"}


def whole_number(form, key, label, minimum, maximum):
    value = form.get(key, "")
    if not re.fullmatch(r"\d{1,3}", value):
        raise ValidationError(f"{label} must be a whole number.")
    number = int(value)
    if not minimum <= number <= maximum:
        raise ValidationError(f"{label} must be between {minimum} and {maximum}.")
    return number


def to_utc(local_time):
    """Reject ambiguous/nonexistent Montreal times rather than guessing at DST."""
    first = local_time.replace(tzinfo=EVENT_ZONE, fold=0)
    second = local_time.replace(tzinfo=EVENT_ZONE, fold=1)
    if first.utcoffset() != second.utcoffset():
        raise ValidationError("This time falls in a daylight-saving clock change. Choose another time.")
    utc_time = first.astimezone(timezone.utc)
    if utc_time.astimezone(EVENT_ZONE).replace(tzinfo=None) != local_time:
        raise ValidationError("This local time does not exist. Choose another time.")
    return utc_time


def event_schedule(form):
    try:
        event_date = date.fromisoformat(form.get("date", ""))
        start = datetime.fromisoformat(f"{event_date}T{form.get('start_time', '')}")
        end = datetime.fromisoformat(f"{event_date}T{form.get('end_time', '')}")
        if start.tzinfo or end.tzinfo:
            raise ValueError("Only local times are accepted")
    except ValueError:
        raise ValidationError("Enter a valid date, start time and end time.")
    duration = whole_number(form, "duration", "Session length", 5, 180)
    gap = whole_number(form, "gap", "Gap", 0, 60)
    if end <= start:
        raise ValidationError("End time must be later than start time on the same day.")
    if to_utc(start) <= datetime.now(timezone.utc):
        raise ValidationError("Choose a start time in the future.")
    if event_date > datetime.now(EVENT_ZONE).date() + timedelta(days=366):
        raise ValidationError("Choose a date within the next year.")
    slots = []
    cursor = start
    while cursor + timedelta(minutes=duration) <= end:
        finish = cursor + timedelta(minutes=duration)
        slots.append({"starts_at": to_utc(cursor).isoformat(),
                      "ends_at": to_utc(finish).isoformat()})
        if len(slots) > 48:
            raise ValidationError("An event can contain at most 48 slots.")
        cursor = finish + timedelta(minutes=gap)
    if not slots:
        raise ValidationError("The time range must fit at least one full session.")
    return {"date": event_date.isoformat(), "start_time": start.strftime("%H:%M"),
            "end_time": end.strftime("%H:%M"), "duration": duration, "gap": gap}, slots
