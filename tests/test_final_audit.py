"""Regression cases found while comparing the final build with the project scope."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from test_app import app, account, book, event, post, token
from test_travel import configure_mapping, mobile_booking, mobile_event
from scripts.backup_data import backup


def slots(app, item):
    return [s for s in app.extensions["store"].read()["slots"] if s["event_id"] == item["id"]]


def test_cross_event_conflicts_include_gap_and_release_on_cancel(app):
    owner = account(app)
    first = event(app, owner, start_time="14:00", end_time="14:20")
    second = event(app, owner, start_time="14:25", end_time="14:45")
    boundary = event(app, owner, start_time="14:30", end_time="14:50")
    assert book(app, app.test_client(), first["id"]).status_code == 200
    assert b"Unavailable" in app.test_client().get(f"/sessions/{second['id']}").data
    assert book(app, app.test_client(), second["id"]).status_code == 409
    assert book(app, app.test_client(), boundary["id"]).status_code == 200
    for reservation in app.extensions["store"].read()["bookings"]:
        post(owner, f"/bookings/{reservation['id']}/cancel")
    assert book(app, app.test_client(), second["id"]).status_code == 200


def test_other_photographers_can_book_same_clock_time(app):
    one = event(app, account(app))
    two = event(app, account(app, "second@example.test"))
    assert book(app, app.test_client(), one["id"]).status_code == 200
    assert book(app, app.test_client(), two["id"]).status_code == 200


def test_racing_different_events_only_accepts_one(app):
    owner = account(app)
    items = [event(app, owner), event(app, owner)]
    visitors = [app.test_client(), app.test_client()]
    for visitor in visitors:
        token(visitor)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda pair: book(app, pair[0], pair[1]["id"]).status_code,
                                zip(visitors, items)))
    assert sorted(results) == [200, 409]


def test_pending_location_request_holds_photographer_time(app):
    configure_mapping(app)
    owner = account(app)
    mobile = mobile_event(app, owner)
    fixed = event(app, owner)
    assert mobile_booking(app, app.test_client(), mobile).status_code == 200
    assert book(app, app.test_client(), fixed["id"]).status_code == 409


def test_empty_slot_crud_and_reserved_slot_protection(app):
    owner = account(app)
    item = event(app, owner)
    one, two = slots(app, item)[:2]
    assert post(owner, f"/slots/{two['id']}/delete").status_code == 200
    assert post(owner, f"/slots/{one['id']}/edit", {"start_time": "14:15"}).status_code == 200
    assert slots(app, item)[0]["starts_at"].endswith("19:15:00+00:00") or "T18:15:" in slots(app, item)[0]["starts_at"]
    assert post(owner, f"/events/{item['id']}/slots/new", {"start_time": "14:30"}).status_code == 400
    assert post(owner, f"/slots/{one['id']}/edit", {"start_time": "14:00"}).status_code == 200
    assert post(owner, f"/events/{item['id']}/slots/new", {"start_time": "14:30"}).status_code == 200
    assert len(slots(app, item)) == 6
    assert book(app, app.test_client(), item["id"]).status_code == 200
    assert post(owner, f"/slots/{one['id']}/delete").status_code == 409
    assert post(owner, f"/slots/{one['id']}/edit", {"start_time": "14:15"}).status_code == 409


def test_new_slot_and_booking_routes_check_owner(app):
    owner = account(app)
    item = event(app, owner)
    slot = slots(app, item)[0]
    book(app, app.test_client(), item["id"])
    booking = app.extensions["store"].read()["bookings"][0]
    stranger = account(app, "stranger@example.test")
    for route in (f"/slots/{slot['id']}/edit", f"/events/{item['id']}/slots/new", f"/bookings/{booking['id']}/edit"):
        assert stranger.get(route).status_code == 404
        assert post(stranger, route, {"start_time": "15:00"}).status_code == 404
    assert post(stranger, f"/slots/{slot['id']}/delete").status_code == 404
    assert post(owner, f"/bookings/{booking['id']}/edit", {"name": "Corrected", "email": "new@example.test", "comments": "Private"}).status_code == 200
    assert app.extensions["store"].read()["bookings"][0]["name"] == "Corrected"


@pytest.mark.parametrize("time", ["14:00:30", "1400", "25:00", "13:59", "17:00"])
def test_invalid_slot_times_fail_without_writes(app, time):
    owner = account(app)
    item = event(app, owner)
    before = slots(app, item)
    assert post(owner, f"/events/{item['id']}/slots/new", {"start_time": time}).status_code == 400
    assert slots(app, item) == before


@pytest.mark.parametrize("corruption", ["null_record", "orphan_slot", "bad_date", "bad_money", "duplicate_id"])
def test_corrupt_records_return_503_without_reset(app, corruption):
    owner = account(app)
    item = event(app, owner)
    data = app.extensions["store"].read()
    if corruption == "null_record": data["events"].append(None)
    if corruption == "orphan_slot": data["slots"][0]["event_id"] = "missing"
    if corruption == "bad_date": data["events"][0]["date"] = "invalid"
    if corruption == "bad_money": data["events"][0]["price_cents"] = "NaN"
    if corruption == "duplicate_id": data["events"].append(dict(data["events"][0]))
    raw = json.dumps(data)
    path = Path(app.config["DATA_PATH"])
    path.write_text(raw)
    assert app.test_client().get("/").status_code == 503
    assert app.test_client().get("/health").status_code == 503
    assert path.read_text() == raw


def test_health_discloses_no_records(app):
    account(app)
    assert app.test_client().get("/health").json == {"status": "ok"}


def test_host_allowlist_and_secure_cookie_configuration(app):
    app.config.update(TRUSTED_HOSTS=["booking.example.test"], SESSION_COOKIE_SECURE=True)
    visitor = app.test_client()
    assert visitor.get("/", base_url="https://attacker.example.test").status_code == 400
    response = visitor.get("/login", base_url="https://booking.example.test")
    assert response.status_code == 200
    assert "Secure" in response.headers["Set-Cookie"]


def test_backup_is_validated_and_never_overwrites(app, tmp_path):
    account(app)
    target = tmp_path / "private-backup.json"
    backup(app.config["DATA_PATH"], target)
    assert json.loads(target.read_text()) == app.extensions["store"].read()
    with pytest.raises(FileExistsError):
        backup(app.config["DATA_PATH"], target)
    source = Path(app.config["DATA_PATH"])
    source.write_text("corrupt")
    with pytest.raises(ValueError):
        backup(source, tmp_path / "invalid-backup.json")
    assert not (tmp_path / "invalid-backup.json").exists()
