"""MiniSession Desk: public booking + a private photographer dashboard."""
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from uuid import uuid4

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from storage import JsonStore, StorageError
from validation import (EVENT_ZONE, ValidationError, email_field, event_details,
                        event_schedule, text_field)


def new_id():
    return uuid4().hex


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DATA_PATH=os.environ.get("DATA_PATH", str(Path(__file__).parent / "instance" / "data.json")),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
        MAX_CONTENT_LENGTH=32 * 1024,
        DEBUG=False,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Set SECRET_KEY before serving the app, or use python run.py for local use.")
    store = JsonStore(app.config["DATA_PATH"])
    app.extensions["store"] = store

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        return session["csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.template_filter("money")
    def money(cents):
        return f"${cents / 100:,.2f}"

    @app.template_filter("local_time")
    def local_time(value):
        return datetime.fromisoformat(value).astimezone(EVENT_ZONE).strftime("%H:%M")

    @app.template_filter("friendly_date")
    def friendly_date(value):
        return datetime.fromisoformat(value).strftime("%a, %b %d, %Y")

    @app.before_request
    def load_user_and_check_csrf():
        g.user = None
        user_id = session.get("user_id")
        if user_id:
            data = store.read()
            g.user = next((u for u in data["users"] if u["id"] == user_id), None)
            if not g.user:
                session.clear()
        if request.method == "POST":
            expected = session.get("csrf_token", "")
            received = request.form.get("csrf_token", "")
            # Compare bytes so a malformed non-ASCII token is rejected, not a 500.
            if not expected or not hmac.compare_digest(expected.encode("utf-8"), received.encode("utf-8")):
                abort(400, description="This form expired. Reload the page and try again.")

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not g.user:
                flash("Please sign in to open your dashboard.", "info")
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    def owned_event(data, event_id):
        # A hidden button is not authorization: check ownership on every request.
        event = next((e for e in data["events"]
                      if e["id"] == event_id and e["owner_id"] == g.user["id"]), None)
        if event is None:
            abort(404)
        return event

    def event_slots(data, event_id):
        booked = {b["slot_id"] for b in data["bookings"]}
        now = utc_now()
        return [dict(s, booked=s["id"] in booked, past=s["starts_at"] <= now)
                for s in sorted(data["slots"], key=lambda s: s["starts_at"])
                if s["event_id"] == event_id]

    @app.get("/")
    def home():
        data = store.read()
        events = []
        for event in sorted(data["events"], key=lambda e: (e["date"], e["start_time"])):
            if event["status"] == "published" and event["date"] >= datetime.now(EVENT_ZONE).date().isoformat():
                slots = event_slots(data, event["id"])
                remaining = sum(not s["booked"] and not s["past"] for s in slots)
                events.append(dict(event, available=remaining, total=len(slots)))
        return render_template("home.html", events=events)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("dashboard"))
        error = None
        if request.method == "POST":
            try:
                name = text_field(request.form, "name", "Name", 80)
                email = email_field(request.form)
                password = request.form.get("password", "")
                if not 10 <= len(password) <= 128:
                    raise ValidationError("Use a password of 10 to 128 characters.")
                if password != request.form.get("confirm_password", ""):
                    raise ValidationError("The passwords do not match.")
                password_hash = generate_password_hash(password)
                with store.transaction() as data:
                    if any(u["email"] == email for u in data["users"]):
                        raise ValidationError("That email is already registered. Sign in instead.")
                    user = {"id": new_id(), "name": name, "email": email,
                            "password_hash": password_hash}
                    data["users"].append(user)
                session.clear()
                session["user_id"] = user["id"]
                flash("Your photographer account is ready.", "success")
                return redirect(url_for("dashboard"))
            except ValidationError as problem:
                error = str(problem)
        return render_template("auth.html", mode="register", error=error), 400 if error else 200

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("dashboard"))
        error = None
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = next((u for u in store.read()["users"] if u["email"] == email), None)
            if len(password) <= 128 and user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                return redirect(url_for("dashboard"))
            error = "The email or password is incorrect."
        return render_template("auth.html", mode="login", error=error), 400 if error else 200

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        data = store.read()
        events = []
        for event in sorted(data["events"], key=lambda e: (e["date"], e["start_time"])):
            if event["owner_id"] == g.user["id"]:
                slots = event_slots(data, event["id"])
                events.append(dict(event, total=len(slots), booked=sum(s["booked"] for s in slots)))
        return render_template("dashboard.html", events=events,
                               total_bookings=sum(e["booked"] for e in events))

    def add_event(data, form):
        details = event_details(form)
        schedule, slots = event_schedule(form)
        event = dict(details, **schedule, id=new_id(), owner_id=g.user["id"], created_at=utc_now())
        data["events"].append(event)
        for slot in slots:
            data["slots"].append(dict(slot, id=new_id(), event_id=event["id"]))
        return event

    @app.route("/events/new", methods=["GET", "POST"])
    @login_required
    def new_event():
        error = None
        if request.method == "POST":
            try:
                with store.transaction() as data:
                    event = add_event(data, request.form)
                flash("Event created. Your schedule is ready.", "success")
                return redirect(url_for("manage_event", event_id=event["id"]))
            except ValidationError as problem:
                error = str(problem)
        defaults = {"date": (datetime.now(EVENT_ZONE).date() + timedelta(days=3)).isoformat(),
                    "start_time": "09:00", "end_time": "12:00", "duration": 20,
                    "gap": 10, "price": "75.00", "status": "published"}
        return render_template("event_form.html", editing=False, values=request.form or defaults,
                               error=error), 400 if error else 200

    @app.post("/events/sample")
    @login_required
    def sample_event():
        sample = {"title": "Golden-hour portraits", "location": "Parc La Fontaine, Montréal",
                  "description": "A relaxed portrait session in the park. Bring a friend, a favourite outfit, and yourself. This is a fictional demo event.",
                  "date": (datetime.now(EVENT_ZONE).date() + timedelta(days=3)).isoformat(),
                  "start_time": "14:00", "end_time": "17:00", "duration": "20", "gap": "10",
                  "price": "75.00", "status": "published"}
        with store.transaction() as data:
            event = add_event(data, sample)
        flash("Sample event created with six real, bookable slots. Use fictional client details.", "success")
        return redirect(url_for("manage_event", event_id=event["id"]))

    @app.get("/events/<event_id>/manage")
    @login_required
    def manage_event(event_id):
        data = store.read()
        event = owned_event(data, event_id)
        slots = event_slots(data, event_id)
        bookings = {b["slot_id"]: b for b in data["bookings"] if b["event_id"] == event_id}
        return render_template("manage.html", event=event, slots=slots, bookings=bookings)

    @app.route("/events/<event_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_event(event_id):
        event = owned_event(store.read(), event_id)
        error = None
        if request.method == "POST":
            try:
                details = event_details(request.form)
                with store.transaction() as data:
                    current = owned_event(data, event_id)
                    current.update(details)
                flash("Event details updated. Existing booking prices are unchanged.", "success")
                return redirect(url_for("manage_event", event_id=event_id))
            except ValidationError as problem:
                error = str(problem)
        values = request.form if request.method == "POST" else dict(event, price=f"{event['price_cents']/100:.2f}")
        return render_template("event_form.html", editing=True, values=values, event=event,
                               error=error), 400 if error else 200

    @app.post("/events/<event_id>/delete")
    @login_required
    def delete_event(event_id):
        with store.transaction() as data:
            owned_event(data, event_id)
            if any(b["event_id"] == event_id for b in data["bookings"]):
                flash("Cancel this event’s bookings before deleting it.", "error")
                return redirect(url_for("manage_event", event_id=event_id))
            data["events"] = [e for e in data["events"] if e["id"] != event_id]
            data["slots"] = [s for s in data["slots"] if s["event_id"] != event_id]
        flash("Event deleted.", "success")
        return redirect(url_for("dashboard"))

    @app.post("/bookings/<booking_id>/cancel")
    @login_required
    def cancel_booking(booking_id):
        with store.transaction() as data:
            booking = next((b for b in data["bookings"] if b["id"] == booking_id), None)
            if not booking:
                abort(404)
            owned_event(data, booking["event_id"])
            event_id = booking["event_id"]
            data["bookings"].remove(booking)
        flash("Booking cancelled. The slot is available again if it has not passed.", "success")
        return redirect(url_for("manage_event", event_id=event_id))

    @app.route("/sessions/<event_id>", methods=["GET", "POST"])
    def public_event(event_id):
        data = store.read()
        event = next((e for e in data["events"] if e["id"] == event_id and e["status"] == "published"), None)
        if not event:
            abort(404)
        error, status = None, 200
        if request.method == "POST":
            try:
                name = text_field(request.form, "name", "Your name", 80)
                email = email_field(request.form)
                slot_id = request.form.get("slot_id", "")
                with store.transaction() as current:
                    live_event = next((e for e in current["events"] if e["id"] == event_id and e["status"] == "published"), None)
                    if not live_event:
                        abort(404)
                    slot = next((s for s in current["slots"] if s["id"] == slot_id and s["event_id"] == event_id), None)
                    if not slot or slot["starts_at"] <= utc_now():
                        raise ValidationError("Choose an available future time slot.")
                    if any(b["slot_id"] == slot_id for b in current["bookings"]):
                        raise ValidationError("That time was just booked. Please choose another slot.")
                    booking = {"id": new_id(), "event_id": event_id, "slot_id": slot_id,
                               "name": name, "email": email, "price_cents": live_event["price_cents"],
                               "created_at": utc_now()}
                    current["bookings"].append(booking)
                # An unguessable receipt plus this session's permission; no public client list.
                receipts = session.get("receipts", [])
                session["receipts"] = (receipts + [booking["id"]])[-10:]
                return redirect(url_for("confirmation", booking_id=booking["id"]))
            except ValidationError as problem:
                error, status = str(problem), 400
                if "just booked" in error:
                    status = 409
                data = store.read()
        owner = next(u for u in data["users"] if u["id"] == event["owner_id"])
        return render_template("public_event.html", event=event, owner_name=owner["name"],
                               slots=event_slots(data, event_id), error=error), status

    @app.get("/confirmation/<booking_id>")
    def confirmation(booking_id):
        if booking_id not in session.get("receipts", []):
            abort(404)
        data = store.read()
        booking = next((b for b in data["bookings"] if b["id"] == booking_id), None)
        if not booking:
            abort(404)
        event = next(e for e in data["events"] if e["id"] == booking["event_id"])
        slot = next(s for s in data["slots"] if s["id"] == booking["slot_id"])
        return render_template("confirmation.html", event=event, booking=booking, slot=slot)

    @app.get("/privacy")
    def privacy():
        return render_template("privacy.html")

    @app.errorhandler(StorageError)
    def storage_error(error):
        app.logger.error("Storage operation failed: %s", error)
        return render_template("error.html", code=503,
                               message="Storage is temporarily unavailable. Your data has not been reset. Ask the local app operator to check the data file."), 503

    def http_error(error):
        messages = {400: error.description, 404: "This page is unavailable or does not belong to your account.",
                    413: "This form is too large. Shorten your entries and try again.",
                    405: "This action requires the correct form submission."}
        return render_template("error.html", code=error.code, message=messages.get(error.code, "Unable to complete this request.")), error.code
    for code in (400, 404, 405, 413):
        app.register_error_handler(code, http_error)
    return app
