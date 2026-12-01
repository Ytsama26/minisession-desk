"""Run: python -m pytest -q. All tests use temporary files and fictional people."""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest

from app import create_app
from storage import JsonStore, StorageError
from validation import EVENT_ZONE, ValidationError, to_utc


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "SECRET_KEY": "tests-only-not-a-real-secret",
                       "DATA_PATH": str(tmp_path / "data.json")})


def token(client):
    client.get("/login", follow_redirects=True)
    with client.session_transaction() as session:
        return session["csrf_token"]


def post(client, path, data=None, follow=True):
    values = dict(data or {}, csrf_token=token(client))
    return client.post(path, data=values, follow_redirects=follow)


def account(app, email="owner@example.test"):
    client = app.test_client()
    result = post(client, "/register", {"name": "Demo Photographer", "email": email,
                   "password": "Demonstration-123!", "confirm_password": "Demonstration-123!"})
    assert result.status_code == 200
    return client


def event(app, client, **changes):
    data = {"title": "Park portraits", "location": "Montréal demo park", "description": "Fictional event.",
            "date": (datetime.now(EVENT_ZONE).date() + timedelta(days=3)).isoformat(),
            "start_time": "14:00", "end_time": "17:00", "duration": "20", "gap": "10",
            "price": "75.00", "status": "published"}
    data.update(changes)
    response = post(client, "/events/new", data)
    assert response.status_code == 200, response.data
    return app.extensions["store"].read()["events"][-1]


def book(app, visitor, event_id, **changes):
    data = app.extensions["store"].read()
    slot = next(s for s in data["slots"] if s["event_id"] == event_id)
    form = {"slot_id": slot["id"], "name": "Alex Example", "email": "alex@example.test"}
    form.update(changes)
    return post(visitor, f"/sessions/{event_id}", form)


def test_register_login_logout_hash_and_cookie(app):
    owner = account(app)
    user = app.extensions["store"].read()["users"][0]
    assert user["password_hash"] != "Demonstration-123!"
    assert "password" not in user
    assert user["password_hash"].startswith("scrypt:")
    post(owner, "/logout")
    assert owner.get("/dashboard").status_code == 302
    assert post(owner, "/login", {"email": user["email"], "password": "wrong"}).status_code == 400
    response = post(owner, "/login", {"email": user["email"], "password": "Demonstration-123!"}, follow=False)
    assert response.status_code == 302
    assert "HttpOnly" in response.headers["Set-Cookie"]
    assert "SameSite=Lax" in response.headers["Set-Cookie"]


def test_registration_validation_and_duplicate_email(app):
    account(app)
    visitor = app.test_client()
    response = post(visitor, "/register", {"name": "Again", "email": "OWNER@example.test",
                    "password": "Demonstration-123!", "confirm_password": "Demonstration-123!"})
    assert response.status_code == 400
    assert len(app.extensions["store"].read()["users"]) == 1
    assert post(visitor, "/register", {"name": " ", "email": "invalid"}).status_code == 400


def test_csrf_required_for_writes(app):
    owner = account(app)
    assert owner.post("/events/sample").status_code == 400
    assert owner.post("/logout", data={"csrf_token": "fake"}).status_code == 400
    assert app.extensions["store"].read()["events"] == []


def test_non_ascii_csrf_token_is_rejected_without_crashing(app):
    owner = account(app)
    assert owner.post("/events/sample", data={"csrf_token": "é-invalid"}).status_code == 400
    assert app.extensions["store"].read()["events"] == []


def test_event_crud(app):
    owner = account(app)
    item = event(app, owner)
    slots = app.extensions["store"].read()["slots"]
    assert len(slots) == 6
    assert slots[0]["starts_at"].endswith("+00:00")
    assert owner.get(f"/events/{item['id']}/manage").status_code == 200
    assert post(owner, f"/events/{item['id']}/edit", {"title": "Updated event", "location": "New park",
                "price": "80.50", "status": "draft"}).status_code == 200
    assert app.extensions["store"].read()["events"][0]["price_cents"] == 8050
    assert app.test_client().get(f"/sessions/{item['id']}").status_code == 404
    assert post(owner, f"/events/{item['id']}/delete").status_code == 200
    assert app.extensions["store"].read()["events"] == []
    assert app.extensions["store"].read()["slots"] == []


@pytest.mark.parametrize("changes", [
    {"title": " "}, {"price": "NaN"}, {"price": "-1"}, {"price": "1.234"},
    {"duration": "0"}, {"duration": "x"}, {"gap": "-1"}, {"start_time": ""},
    {"end_time": "13:00"}, {"date": "2020-01-01"}, {"status": "forged"},
    {"start_time": "14:00:30"}, {"start_time": "1400"}, {"date": "20261203"},
    {"duration": "5", "gap": "0", "start_time": "00:00", "end_time": "23:00"},
])
def test_bad_event_input_does_not_write_or_crash(app, changes):
    owner = account(app)
    values = {"title": "Event", "location": "Demo", "price": "75", "status": "published",
              "date": (datetime.now(EVENT_ZONE).date() + timedelta(days=3)).isoformat(),
              "start_time": "14:00", "end_time": "17:00", "duration": "20", "gap": "10"}
    values.update(changes)
    assert post(owner, "/events/new", values).status_code == 400
    assert app.extensions["store"].read()["events"] == []


def test_booking_privacy_price_and_duplicate(app):
    owner = account(app)
    item = event(app, owner)
    visitor = app.test_client()
    response = book(app, visitor, item["id"], price_cents="1", owner_id="forged")
    assert response.status_code == 200
    data = app.extensions["store"].read()
    booking = data["bookings"][0]
    assert booking["price_cents"] == 7500
    assert b"Alex Example" in response.data
    public = app.test_client().get(f"/sessions/{item['id']}")
    assert b"Alex Example" not in public.data and b"alex@example.test" not in public.data
    assert app.test_client().get(f"/confirmation/{booking['id']}").status_code == 404
    assert book(app, app.test_client(), item["id"]).status_code == 409
    assert len(app.extensions["store"].read()["bookings"]) == 1


def test_invalid_booking_and_slot_from_another_event(app):
    owner = account(app)
    one = event(app, owner)
    two = event(app, owner)
    visitor = app.test_client()
    assert book(app, visitor, one["id"], email="invalid").status_code == 400
    assert book(app, visitor, one["id"], name=" ").status_code == 400
    assert book(app, visitor, one["id"], slot_id="missing").status_code == 400
    other = next(s for s in app.extensions["store"].read()["slots"] if s["event_id"] == two["id"])
    assert book(app, visitor, one["id"], slot_id=other["id"]).status_code == 400
    assert app.extensions["store"].read()["bookings"] == []


def test_other_owner_cannot_view_edit_delete_or_cancel(app):
    owner = account(app)
    item = event(app, owner)
    book(app, app.test_client(), item["id"])
    booking = app.extensions["store"].read()["bookings"][0]
    stranger = account(app, "other@example.test")
    assert b"Park portraits" not in stranger.get("/dashboard").data
    assert stranger.get(f"/events/{item['id']}/manage").status_code == 404
    assert stranger.get(f"/events/{item['id']}/edit").status_code == 404
    assert post(stranger, f"/events/{item['id']}/edit", {"title": "Stolen", "location": "X", "price": "0", "status": "published"}).status_code == 404
    assert post(stranger, f"/events/{item['id']}/delete").status_code == 404
    assert post(stranger, f"/bookings/{booking['id']}/cancel").status_code == 404
    assert len(app.extensions["store"].read()["bookings"]) == 1


def test_cancel_reopens_slot_and_delete_requires_empty_event(app):
    owner = account(app)
    item = event(app, owner)
    visitor = app.test_client()
    book(app, visitor, item["id"])
    booking = app.extensions["store"].read()["bookings"][0]
    post(owner, f"/events/{item['id']}/delete")
    assert len(app.extensions["store"].read()["events"]) == 1
    post(owner, f"/bookings/{booking['id']}/cancel")
    assert app.extensions["store"].read()["bookings"] == []
    assert visitor.get(f"/confirmation/{booking['id']}").status_code == 404
    assert book(app, visitor, item["id"]).status_code == 200


def test_xss_escaped_in_event_and_client_name(app):
    owner = account(app)
    attack = "<script>alert('x')</script>"
    item = event(app, owner, title=attack)
    page = app.test_client().get(f"/sessions/{item['id']}")
    assert attack.encode() not in page.data
    assert b"&lt;script&gt;" in page.data
    book(app, app.test_client(), item["id"], name=attack)
    page = owner.get(f"/events/{item['id']}/manage")
    assert attack.encode() not in page.data
    assert b"&lt;script&gt;" in page.data


def test_simultaneous_last_slot_only_one_wins(app):
    owner = account(app)
    item = event(app, owner, start_time="14:00", end_time="14:20")
    clients = [app.test_client() for _ in range(6)]
    for client in clients:
        token(client)
    with ThreadPoolExecutor(max_workers=6) as pool:
        statuses = list(pool.map(lambda c: book(app, c, item["id"]).status_code, clients))
    assert statuses.count(200) == 1
    assert statuses.count(409) == 5
    assert len(app.extensions["store"].read()["bookings"]) == 1


def test_data_survives_new_application_instance(app):
    owner = account(app)
    item = event(app, owner)
    book(app, app.test_client(), item["id"])
    restarted = create_app({"TESTING": True, "SECRET_KEY": "a-new-test-session-secret",
                           "DATA_PATH": app.config["DATA_PATH"]})
    assert len(restarted.extensions["store"].read()["bookings"]) == 1
    assert restarted.test_client().get(f"/sessions/{item['id']}").status_code == 200


def test_daylight_saving_ambiguities_rejected():
    with pytest.raises(ValidationError):
        to_utc(datetime(2027, 3, 14, 2, 30))
    with pytest.raises(ValidationError):
        to_utc(datetime(2027, 11, 7, 1, 30))
    assert to_utc(datetime(2027, 1, 10, 14, 0)).hour == 19
    assert to_utc(datetime(2027, 7, 10, 14, 0)).hour == 18


def test_corrupted_storage_is_not_reset(app):
    from pathlib import Path
    path = Path(app.config["DATA_PATH"])
    path.write_text("corrupt data", encoding="utf-8")
    assert app.test_client().get("/").status_code == 503
    assert path.read_text() == "corrupt data"


def test_sample_and_security_headers(app):
    owner = account(app)
    response = post(owner, "/events/sample")
    assert response.status_code == 200
    assert len(app.extensions["store"].read()["slots"]) == 6
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "script-src 'self'" in response.headers["Content-Security-Policy"]
