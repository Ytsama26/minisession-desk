# MiniSession Desk

SOEN 287, Fall 2026 · Team Groundbreaker · Solo project
**Team member: Yedidia Tshitenge Ntambue** · Section Q QC

A booking application for independent photographers. Photographers publish session days and manage reservations; clients choose an available time, provide private comments and see the price without creating an account. Sessions use a fixed venue or the client's address with automatic road-distance pricing.

**Live application:** [yedidiat.pythonanywhere.com](https://yedidiat.pythonanywhere.com/). It runs on PythonAnywhere's free Beginner plan. HTTPS, booking/privacy controls, automatic travel pricing and persistence after a web-worker reload were verified on December 3, 2026. Register a photographer account to create your own events; local accounts and bookings are separate from the hosted version.

Repository: [Ytsama26/minisession-desk](https://github.com/Ytsama26/minisession-desk). The TA's November 26 announcement makes deployment optional for bonus points; the local application remains a presentation fallback. Use the [`final` tag](https://github.com/Ytsama26/minisession-desk/tree/final) for the submission snapshot. See the [submission checklist](docs/SUBMISSION_CHECKLIST.md). The [AI collaboration log](AI_LOG.md) records four representative requests, outputs and corrections, with the scope of assistance stated.

## Stack and features

Python 3.10+ (tested on 3.12), Flask, Jinja, Werkzeug scrypt, Waitress, semantic HTML, responsive CSS and vanilla JavaScript. JSON storage; no SQL or frontend framework.

- Photographer accounts and an owner-isolated CRUD dashboard.
- Create, edit, publish/unpublish and delete events; add/edit/remove empty slots; edit booking contact details and cancel bookings.
- One booking per slot, plus cross-event overlap prevention for the same photographer, including required gaps.
- Live slot preview, time filters, address lookup, driving-distance prices and private comments.
- Private browser-session receipts, location review and client approval of changed quotes.
- Atomic JSON writes, record-integrity checks and private backups.
- Photographer-owned Gmail connections, booking emails, delivery warnings and protected resending.
- Optional Google account sign-in; hidden until the operator configures a valid Google client ID.

## Windows setup

Extract the entire ZIP. In `minisession-desk`, double-click **START_WINDOWS.cmd**. Keep the console open and visit **http://127.0.0.1:5000**.

Alternatively, open PowerShell in that folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

If `py` is missing, use `python` instead of `py -3`. Activation is unnecessary. Internet is needed to install dependencies and for automatic address lookup. Fixed-venue bookings work locally after installation.

## macOS / Linux setup

Run `bash START_MAC_LINUX.sh`, or create a virtual environment, install `requirements.txt` and run `python run.py`. Open http://127.0.0.1:5000. Stop with Ctrl+C. Run only one server process against a data file.

There are no built-in credentials. Register your own photographer account. **Use portrait template** creates six slots three days ahead. Open its public page in an incognito window to act as a client. Use fictional details for rehearsals.

## Automatic travel pricing

For a mobile event, enter a complete public starting address in Greater Montréal, a rate and a one-way/round-trip policy. The default $0.75/km is an editable product example, not an official rate.

The client enters the complete destination address. Photon resolves the addresses and municipality; OSRM calculates driving distance. The page automatically displays the matched address, distance and price. **Clients never enter distance.** They must confirm the matched address before submitting. Unknown, ambiguous or unavailable routes show errors instead of fabricated distances or zero fees.

The free area is the **82 CMM municipalities**, identified from the resolved Québec municipality and the list in `travel.py`. Outside the area, the entire road distance from the starting point is billable; the portion inside the region is not subtracted. Distance rounds to 0.1 km; fees round half up to integer cents.

| $75 session, $0.75/km | Travel | Total |
| --- | ---: | ---: |
| Destination in Greater Montréal | $0 | $75 |
| Outside, 120 km, one-way policy | $90 | $165 |
| Outside, 120 km, round-trip policy | $180 | $255 |

Quotes are signed, expire after 15 minutes and are bound to the exact address, pricing policy, event/reservation and browser session. Python verifies them and ignores submitted distance/total fields. Existing reservations retain their original price and location terms after event edits.

Fixed bookings confirm immediately. Mobile bookings reserve the slot as `pending_review`. The photographer recalculates/checks the address and travel feasibility. An unchanged address and total confirm the request; changes become `awaiting_client`. The client refreshes the original receipt and accepts or declines. Declining releases the slot; quote revisions reject stale approval. No payments occur.

When the photographer's email account is connected, the app sends booking details from that exact address after saving the reservation, and sends updates after review or client approval. Pending requests are explicitly labelled as pending. Failures leave the booking intact and show an email warning; the owner can resend from Manage. Connect each sender privately using [the email setup instructions](docs/DEPLOYMENT.md#booking-confirmation-emails). A test address such as `alex@power.test` cannot send real mail. SMTP acceptance does not guarantee inbox delivery.

The revised submission includes email connections and the tested Google sign-in implementation. Google sign-in is **not active on the hosted site**: its Google client ID is still missing. Email/password login works independently. Google login does not authorize sending Gmail; photographers connect their sender separately. See [Google setup](docs/GOOGLE_SIGNIN.md) and [email setup](docs/EMAIL_SETUP.md). Unsupported provider choices are hidden.

Gaps prevent overlapping reservations but do not optimize driving time between different venues. The photographer checks that during review. Pending requests hold their slots until resolved or cancelled.

## Code and JSON model

| File | Responsibility |
| --- | --- |
| `app.py` | Routes, sessions, CSRF, ownership, signed quotes and booking transactions |
| `validation.py` | Input validation, schedule generation and Montréal/DST conversion |
| `scheduling.py` | Cross-event conflicts and safe empty-slot changes |
| `storage.py`, `data_integrity.py` | JSON transactions, atomic replacement and record/relation checks |
| `routing.py`, `travel.py` | Map providers, free service area and integer-cent pricing |
| `mailer.py`, `notifications.py` | Booking message formatting, delivery status and protected resending |
| `email_connections.py`, `email_transport.py`, `email_vault.py` | Sender verification, TLS transport and encrypted private credentials |
| `microsoft_mail.py`, `google_signin.py` | Optional Microsoft mail authorization and verified Google account login |
| `templates/`, `static/` | Escaped HTML, responsive styling and DOM interactions |
| `tests/`, `scripts/` | Regression checks, HTML validation and private backups |
| `docs/` | Deployment instructions, verification results, submission checklist and presentation guide |
| `submission/`, `scripts/build_report.py` | Final PDF and the fonts/source needed to rebuild it; optional for running the app |

`instance/data.json` holds `users`, `events`, `slots`, `bookings`. A user owns events, an event owns slots, and a booking references its event and unique slot. A Google-linked user also has a unique `google_subject`; only Google-only accounts may have a null password hash. Sender credentials are encrypted in a separate private file. IDs are random UUIDs; money is cents, distance is tenths of kilometres, timestamps are UTC. All displayed appointment times use `America/Toronto`. Ambiguous/nonexistent DST times are rejected.

## Security and limits

Passwords use scrypt hashes. Every POST needs a session CSRF token. Login replaces the session. Private routes verify ownership on the server. Jinja escapes user text; JavaScript uses `textContent`; CSP blocks inline scripts. Receipts require both the booking ID and the creating browser's session. Cookies are HttpOnly/SameSite=Lax; HTTPS hosting must set `COOKIE_SECURE=1`.

A single-process lock covers availability checks and writes. Data is saved through fsync and atomic replacement. **One Waitress process/one service instance** must use persistent storage. Multiple workers/replicas sharing the file are unsupported. Invalid storage produces 503 without resetting records.

Limits: no password reset, verification at password-account registration, general request rate limiting, customer accounts, account-deletion UI, payments, calendar sync or automatic retention. Sender connection has its own mailbox verification and rate limits. Email requires an authorized sender and runs synchronously with finite timeouts. There is no background retry, bounce tracking, cancellation email or inbox-delivery guarantee; manual resends have a cooldown. Losing the receipt cookie requires contacting the photographer. Map data and public provider availability have limits; matched-address confirmation and owner review remain necessary. Addresses/coordinates go to map providers; names/emails/comments do not. Booking email details go to the configured email provider. See `/privacy`.

## Upgrade and backups

Stop the old server and keep a private backup. Extract this package separately, then copy your existing `instance` folder into the new project before starting it. Never publish runtime data.

```powershell
.\.venv\Scripts\python.exe scripts\backup_data.py instance\data.json backups\data-2026-12-01.json
```

This validates a snapshot and refuses to overwrite existing files. Keep backups private and off the host. Restore only with the server stopped: preserve the current file, copy a known-good backup to the configured data path, restart and verify `/health` and the dashboard.

## Verification and final submission

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

[Verification results](docs/VERIFICATION.md) record completed checks and their limits. The [presentation guide](docs/FINAL_PRESENTATION.md) contains the nine-minute flow and defense notes. The [four-page report](submission/Final_Report.pdf) includes the architecture, security review and AI collaboration examples.

[Deployment instructions](docs/DEPLOYMENT.md) document the verified free PythonAnywhere setup. Renew the free web app from its Web tab before **January 3, 2027**, then monthly if it is still needed. The local launchers above remain the presentation fallback.

Clone this repository to get the source and its development history. See the [submission checklist](docs/SUBMISSION_CHECKLIST.md) for the `final` version, presentation rehearsal and Moodle submission. Hosting is optional and is not a prerequisite for submission.

Photographers can use **Dashboard → Connect your email** to configure booking emails. See [email setup and provider limits](docs/EMAIL_SETUP.md).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Missing Flask | Install requirements with the same virtual-environment Python used to run the app. |
| Port already used | Stop the older server; run one copy only. |
| Form expired after restart | Reload the form. Keep SECRET_KEY and the local instance/session-key stable; changing keys also requires reconnecting email accounts. |
| Event absent publicly | Publish it and choose a future date. |
| Slot unavailable | Check this event and overlapping events owned by the same photographer. |
| Address lookup fails | Include street number, municipality and postal code; check the origin too. Retry if the provider is unavailable. |
| Storage unavailable | Stop the app and inspect/restore a private backup. Do not delete data to bypass the error. |
