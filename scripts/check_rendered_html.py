"""Optional local HTML check: install requirements-validation.txt and Java first."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from html5validator import Validator
from test_app import account, event, book, create_app
from test_travel import mobile_event, mobile_booking, stored, review, configure_mapping, REVISED
from google_signin import GoogleSignIn


def main():
    # Both application data and rendered pages are temporary; no server is started.
    with TemporaryDirectory() as directory:
        output = Path(directory)
        app = create_app({"TESTING": True, "SECRET_KEY": "html-check-only",
                          "DATA_PATH": str(output / "data.json")})
        configure_mapping(app)
        guest = app.test_client()
        pages = {name: guest.get(path) for name, path in [
            ("home-empty", "/"), ("login", "/login"), ("register", "/register"),
            ("privacy", "/privacy"), ("error", "/missing")]}
        app.extensions["google_signin"] = GoogleSignIn("123456789-html-check.apps.googleusercontent.com", enabled=False)
        pages["google-login"] = guest.get("/login")
        pages["google-register"] = guest.get("/register")
        pages["google-privacy"] = guest.get("/privacy")
        owner = account(app)
        pages["dashboard-empty"] = owner.get("/dashboard")
        pages["email-settings"] = owner.get("/settings/email")
        service = app.extensions["email_service"]
        service.gmail_only = True
        pages["email-settings-free-host"] = owner.get("/settings/email")
        service.gmail_only = False
        import time
        photographer = app.extensions["store"].read()["users"][0]
        with service.vault.transaction() as connections:
            connections["pending"][photographer["id"]] = {"expires": time.time() + 600}
        pages["email-settings-verification"] = owner.get("/settings/email")
        with service.vault.transaction() as connections:
            connections["pending"] = {}
            connections["accounts"][photographer["id"]] = {"provider": "gmail", "email": photographer["email"], "status": "connected"}
        pages["email-settings-connected"] = owner.get("/settings/email")
        with service.vault.transaction() as connections:
            connections["accounts"] = {}
        pages["new-event"] = owner.get("/events/new")
        item = event(app, owner)
        pages["home"] = guest.get("/")
        pages["dashboard"] = owner.get("/dashboard")
        pages["edit-event"] = owner.get(f"/events/{item['id']}/edit")
        pages["add-slot"] = owner.get(f"/events/{item['id']}/slots/new")
        first_slot = app.extensions["store"].read()["slots"][0]
        pages["edit-slot"] = owner.get(f"/slots/{first_slot['id']}/edit")
        pages["public-event"] = guest.get(f"/sessions/{item['id']}")
        pages["confirmation"] = book(app, guest, item["id"])
        first_booking = app.extensions["store"].read()["bookings"][0]
        pages["edit-booking"] = owner.get(f"/bookings/{first_booking['id']}/edit")
        pages["manage"] = owner.get(f"/events/{item['id']}/manage")
        pages["duplicate-error"] = book(app, app.test_client(), item["id"])
        mobile = mobile_event(app, owner, start_time="10:00", end_time="12:00")
        client = app.test_client()
        pages["mobile-public"] = client.get(f"/sessions/{mobile['id']}")
        pages["mobile-pending"] = mobile_booking(app, client, mobile)
        booking = stored(app)
        pages["travel-review"] = owner.get(f"/bookings/{booking['id']}/review")
        pages["mobile-manage"] = owner.get(f"/events/{mobile['id']}/manage")
        review(app, owner, booking, client_address=REVISED)
        pages["revised-quote"] = client.get(f"/confirmation/{booking['id']}")
        files = []
        for name, response in pages.items():
            path = output / f"{name}.html"
            path.write_bytes(response.data)
            files.append(str(path))
        # --warnings prints advisories too, including old native date/time support notices.
        issues = Validator(errors_only="--warnings" not in sys.argv).validate(files)
        print(f"Checked {len(files)} rendered pages; reported issues: {issues}")
        return bool(issues)


if __name__ == "__main__":
    sys.exit(main())
