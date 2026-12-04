"""Render actual templates with fictional data for the DOM regression check."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_app import create_app, account, event
from test_travel import configure_mapping, mobile_event, mobile_booking, stored
from google_signin import GoogleSignIn

with TemporaryDirectory() as directory:
    app = create_app({"TESTING": True, "SECRET_KEY": "dom-fixture-only",
                      "DATA_PATH": str(Path(directory) / "data.json")})
    configure_mapping(app)
    owner = account(app)
    fixed = event(app, owner, start_time="10:00", end_time="14:00", duration="60", gap="0")
    mobile = mobile_event(app, owner, start_time="16:00", end_time="17:00")
    visitor = app.test_client()
    pages = {"newEvent": owner.get("/events/new").get_data(as_text=True),
             "fixed": visitor.get(f"/sessions/{fixed['id']}").get_data(as_text=True),
             "mobile": visitor.get(f"/sessions/{mobile['id']}").get_data(as_text=True)}
    mobile_booking(app, visitor, mobile)
    booking = stored(app)
    pages["review"] = owner.get(f"/bookings/{booking['id']}/review").get_data(as_text=True)
    app.extensions["google_signin"] = GoogleSignIn("123456789-dom-check.apps.googleusercontent.com", enabled=False)
    pages["googleLogin"] = visitor.get("/login").get_data(as_text=True)
    print(json.dumps(pages))
