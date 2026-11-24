"""Travel quotes are estimates from entered road distance, not geocoded routes."""
import pytest
from test_app import app, account, event, book, post, token
from app import create_app
from travel import CMM_MUNICIPALITIES, city_key, travel_quote


def mobile_event(app, owner, **changes):
    values = {"location_mode": "client", "location": "", "travel_origin": "Studio, Montréal",
              "travel_rate": "0.75", "travel_basis": "one_way"}
    values.update(changes)
    return event(app, owner, **values)


def mobile_booking(app, visitor, item, **changes):
    values = {"client_address": "100 Example Street, Québec, QC", "municipality": "Québec",
              "distance_km": "120", "comments": "Please allow time for a wheelchair user."}
    values.update(changes)
    return book(app, visitor, item["id"], **values)


def stored(app):
    return app.extensions["store"].read()["bookings"][-1]


def review(app, owner, booking, **changes):
    form = {"municipality": booking["municipality"],
            "distance_km": str(booking["distance_tenths"] / 10), "verified": "yes",
            "quote_revision": str(booking["quote_revision"])}
    form.update(changes)
    return post(owner, f"/bookings/{booking['id']}/review", form)


def test_comments_saved_private_and_escaped(app):
    owner = account(app)
    item = event(app, owner)
    visitor = app.test_client()
    note = "<script>alert('private')</script>\nPlease bring a backdrop."
    response = book(app, visitor, item["id"], comments=note)
    assert response.status_code == 200
    assert stored(app)["comments"] == note
    assert b"Please bring a backdrop" in response.data
    assert b"&lt;script&gt;" in response.data
    private = owner.get(f"/events/{item['id']}/manage")
    assert b"Please bring a backdrop" in private.data and note.encode() not in private.data
    assert b"Please bring a backdrop" not in app.test_client().get(f"/sessions/{item['id']}").data
    assert app.test_client().get(f"/confirmation/{stored(app)['id']}").status_code == 404


def test_comment_limit_is_enforced_on_server(app):
    owner = account(app)
    item = event(app, owner)
    assert book(app, app.test_client(), item["id"], comments="x" * 1001).status_code == 400
    assert app.extensions["store"].read()["bookings"] == []


def test_all_82_free_municipalities_and_normalized_names():
    assert len(set(CMM_MUNICIPALITIES)) == 82
    policy = {"base_price_cents": 7500, "travel_rate_cents": 75, "travel_basis": "round_trip"}
    for city in CMM_MUNICIPALITIES:
        quote = travel_quote(policy, {"municipality": city})
        assert quote["price_cents"] == 7500
        assert quote["travel_fee_cents"] == 0
    assert city_key("  MONTREAL ") == city_key("Montréal")
    assert city_key("Contrecœur") == city_key("Contrecoeur")
    assert travel_quote(policy, {"municipality": "Terrebonne"})["in_free_area"]
    assert travel_quote(policy, {"municipality": "Mascouche"})["in_free_area"]


@pytest.mark.parametrize("basis,fee,total", [("one_way", 9000, 16500), ("round_trip", 18000, 25500)])
def test_outside_travel_calculation_and_ignored_forged_amounts(app, basis, fee, total):
    owner = account(app)
    item = mobile_event(app, owner, travel_basis=basis)
    visitor = app.test_client()
    response = mobile_booking(app, visitor, item, price_cents="1", travel_fee_cents="0",
                              travel_rate_cents="1", in_free_area="true", status="confirmed")
    assert response.status_code == 200
    booking = stored(app)
    assert booking["travel_fee_cents"] == fee and booking["price_cents"] == total
    assert booking["status"] == "pending_review" and booking["base_price_cents"] == 7500
    assert b"photographer is reviewing" in response.data
    assert mobile_booking(app, app.test_client(), item).status_code == 409


def test_local_booking_no_fee_and_unchanged_quote_confirmation(app):
    owner = account(app)
    item = mobile_event(app, owner)
    visitor = app.test_client()
    assert mobile_booking(app, visitor, item, municipality="montreal", distance_km="").status_code == 200
    booking = stored(app)
    assert booking["municipality"] == "Montréal" and booking["price_cents"] == 7500
    assert review(app, owner, booking).status_code == 200
    assert stored(app)["status"] == "confirmed"
    assert b"booked" in visitor.get(f"/confirmation/{booking['id']}").data


@pytest.mark.parametrize("distance", ["", "-1", "0", "NaN", "Infinity", "1e3", "1.25", "1500.1"])
def test_invalid_distance_never_writes(app, distance):
    owner = account(app)
    item = mobile_event(app, owner)
    assert mobile_booking(app, app.test_client(), item, distance_km=distance).status_code == 400
    assert app.extensions["store"].read()["bookings"] == []


def test_cent_rounding_is_half_up():
    quote = travel_quote({"base_price_cents": 7500, "travel_rate_cents": 75, "travel_basis": "one_way"},
                         {"municipality": "Québec", "distance_km": "0.1"})
    assert quote["travel_fee_cents"] == 8


def test_mobile_address_and_city_are_required(app):
    owner = account(app)
    item = mobile_event(app, owner)
    visitor = app.test_client()
    assert mobile_booking(app, visitor, item, client_address=" ").status_code == 400
    assert mobile_booking(app, visitor, item, municipality="").status_code == 400
    assert mobile_booking(app, visitor, item, client_address="x" * 241).status_code == 400
    assert app.extensions["store"].read()["bookings"] == []


def test_fixed_bookings_ignore_travel_fields(app):
    owner = account(app)
    item = event(app, owner)
    assert book(app, app.test_client(), item["id"], municipality="Québec", distance_km="900",
                location_mode="client", travel_fee_cents="50000").status_code == 200
    booking = stored(app)
    assert booking["price_cents"] == 7500 and booking["travel_fee_cents"] == 0
    assert booking["location_mode"] == "fixed" and booking["status"] == "confirmed"


def test_revised_quote_requires_client_approval_and_blocks_stale_pages(app):
    owner = account(app)
    item = mobile_event(app, owner)
    visitor = app.test_client()
    mobile_booking(app, visitor, item)
    original = stored(app)
    assert review(app, owner, original, distance_km="140", review_note="Verified driving route.").status_code == 200
    revised = stored(app)
    assert revised["status"] == "awaiting_client" and revised["price_cents"] == 18000
    path = f"/confirmation/{revised['id']}/respond"
    assert post(app.test_client(), path, {"decision": "accept", "quote_revision": "1"}).status_code == 404
    assert post(visitor, path, {"decision": "accept", "quote_revision": "0"}).status_code == 409
    assert review(app, owner, original, distance_km="160").status_code == 409
    assert b"Verified driving route" in visitor.get(f"/confirmation/{revised['id']}").data
    assert post(visitor, path, {"decision": "accept", "quote_revision": "1", "price_cents": "1"}).status_code == 200
    assert stored(app)["status"] == "confirmed" and stored(app)["price_cents"] == 18000
    assert review(app, owner, revised).status_code == 400


def test_declining_revised_quote_releases_slot(app):
    owner = account(app)
    item = mobile_event(app, owner)
    visitor = app.test_client()
    mobile_booking(app, visitor, item)
    review(app, owner, stored(app), distance_km="130")
    booking = stored(app)
    assert post(visitor, f"/confirmation/{booking['id']}/respond",
                {"decision": "decline", "quote_revision": "1"}).status_code == 200
    assert app.extensions["store"].read()["bookings"] == []
    assert mobile_booking(app, app.test_client(), item).status_code == 200


def test_review_is_private_and_requires_verification(app):
    owner = account(app)
    item = mobile_event(app, owner)
    mobile_booking(app, app.test_client(), item)
    booking = stored(app)
    stranger = account(app, "stranger@example.test")
    route = f"/bookings/{booking['id']}/review"
    assert stranger.get(route).status_code == 404
    assert review(app, stranger, booking).status_code == 404
    assert review(app, owner, booking, verified="").status_code == 400
    assert owner.post(route).status_code == 400  # CSRF
    assert stored(app)["status"] == "pending_review"


def test_event_edits_do_not_change_existing_quote_terms(app):
    owner = account(app)
    item = mobile_event(app, owner)
    visitor = app.test_client()
    mobile_booking(app, visitor, item)
    booking = stored(app)
    assert post(owner, f"/events/{item['id']}/edit", {"title": "New terms", "description": "",
                "location_mode": "client", "travel_origin": "Another studio", "travel_rate": "2.00",
                "travel_basis": "round_trip", "price": "200", "status": "published"}).status_code == 200
    assert review(app, owner, booking, distance_km="140").status_code == 200
    saved = stored(app)
    assert saved["price_cents"] == 18000 and saved["travel_rate_cents"] == 75
    assert saved["travel_basis"] == "one_way" and saved["travel_origin"] == "Studio, Montréal"


def test_legacy_bookings_still_render_and_generated_copy_is_cleaned(app):
    owner = account(app)
    item = event(app, owner)
    visitor = app.test_client()
    book(app, visitor, item["id"])
    with app.extensions["store"].transaction() as data:
        data["events"][0]["description"] = ("A relaxed portrait session in the park. Bring a friend, "
            "a favourite outfit, and yourself. This is a fictional demo event.")
        for key in ["location_mode", "travel_origin", "travel_rate_cents", "travel_basis"]:
            data["events"][0].pop(key)
        booking = data["bookings"][0]
        for key in list(booking):
            if key not in ("id", "event_id", "slot_id", "name", "email", "price_cents", "created_at"):
                del booking[key]
    restarted = create_app({"TESTING": True, "SECRET_KEY": app.config["SECRET_KEY"], "DATA_PATH": app.config["DATA_PATH"]})
    assert len(restarted.extensions["store"].read()["bookings"]) == 1
    assert "fictional demo" not in restarted.extensions["store"].read()["events"][0]["description"]
    assert visitor.get(f"/confirmation/{booking['id']}").status_code == 200
    assert owner.get(f"/events/{item['id']}/manage").status_code == 200


def test_no_built_in_demo_wording_in_site(app):
    guest = app.test_client()
    for path in ["/", "/login", "/register", "/privacy"]:
        html = guest.get(path).get_data(as_text=True).lower()
        for word in ["demo", "fictional", "soen", "milestone"]:
            assert word not in html
    owner = account(app)
    with app.extensions["store"].transaction() as data:
        data["users"][0]["name"] = "Portrait Studio"
    response = post(owner, "/events/portrait-template")
    assert response.status_code == 200
    assert "demo" not in response.get_data(as_text=True).lower()
    assert "sample event" not in owner.get("/dashboard").get_data(as_text=True).lower()


@pytest.mark.parametrize("changes", [
    {"travel_rate": "-1"}, {"travel_rate": "NaN"}, {"travel_rate": "20.01"},
    {"travel_rate": "1.234"}, {"travel_origin": " "}, {"travel_basis": "invalid"},
    {"location_mode": "invalid"}, {"duration": "721"}, {"gap": "241"},
])
def test_invalid_travel_policy_rejected(app, changes):
    from datetime import datetime, timedelta
    from validation import EVENT_ZONE
    owner = account(app)
    values = {"title": "Mobile service", "location_mode": "client", "travel_origin": "Studio",
              "travel_rate": "0.75", "travel_basis": "one_way", "price": "75", "status": "published",
              "date": (datetime.now(EVENT_ZONE).date() + timedelta(days=3)).isoformat(),
              "start_time": "09:00", "end_time": "18:00", "duration": "60", "gap": "90"}
    values.update(changes)
    assert post(owner, "/events/new", values).status_code == 400
    assert app.extensions["store"].read()["events"] == []


def test_long_session_and_travel_gap_supported(app):
    owner = account(app)
    item = mobile_event(app, owner, start_time="09:00", end_time="18:00", duration="480", gap="120")
    assert item["duration"] == 480 and item["gap"] == 120
    assert len(app.extensions["store"].read()["slots"]) == 1
