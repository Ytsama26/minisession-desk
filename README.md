# MiniSession Desk

SOEN 287 · Team Groundbreaker · Solo project · Milestone build, November 24, 2026.

A small scheduling app for independent photographers. A photographer publishes a day of mini sessions; visitors reserve one available time without creating an account. The owner manages events and bookings in a private dashboard.

This is executable Flask code with real JSON persistence, not Swagger documentation or a clickable mock-up. It was generated with AI assistance for this milestone. Read `AI_LOG.md` and understand the code before presenting it.

## Start here

Requires Python 3.10+ (tested with Python 3.12). Internet is needed for the first dependency installation. After that, the local demo uses no external services. Extract the entire ZIP before running anything.

### Windows: easiest option

Double-click `START_WINDOWS.cmd`. It creates a virtual environment, installs the dependencies if needed, and starts the app. Keep the console window open. Open **http://127.0.0.1:5000** in Chrome, Edge or Firefox.

If double-clicking does not work, open PowerShell in this project folder and run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

If `py` is unavailable but Python is installed, replace `py -3` with `python`. Virtual-environment activation is unnecessary.

### macOS / Linux

Open a terminal in this folder:

```bash
bash START_MAC_LINUX.sh
```

Or run the commands separately:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

Open **http://127.0.0.1:5000**. Stop with Ctrl+C. Do not run a second server on the same data file.

## First demonstration

1. Create a photographer account with a fictional email and a password of at least 10 characters. There is no built-in account or password.
2. Click **Add sample event** in the dashboard. This creates a real event three days ahead, with six bookable slots and no client data. You can also create an event manually.
3. Copy its public booking-page URL into an incognito/private window.
4. Choose a time and book with `Alex Example` and `alex@example.test`.
5. Return to the owner window, refresh Manage, and see the booking.
6. Edit the event, cancel the booking, and verify that its time becomes available again.

The decorative schedule on the home-page hero is clearly marked Preview. The event cards beneath it, dashboard records and booking forms use the actual server data.

Read **`DEMO_GUIDE.md` next** for a 9-minute-30-second presentation, a setup checklist, likely questions and code pointers.

## What works

| Course requirement | Implementation |
| --- | --- |
| Public page | Home page and published event booking pages |
| Register / login | Server validation; scrypt password hashes; signed session cookies |
| Private per-user CRUD | Create/read/edit/delete events; each protected route checks ownership |
| JavaScript DOM feature | Live schedule count, morning/afternoon filter, selected-time summary |
| Server validation | Required text, email, numeric bounds, dates, status and slot ownership |
| Persistence without SQL | JSON file with users, events, slots and bookings |
| Authentication and authorization | Login decorator plus owner checks; private receipt permissions |
| Working end-to-end workflow | Owner creates event → guest books → owner manages/cancels |

The milestone minimum is working front end and an authentication skeleton. This build also implements the main booking workflow. Final submission still needs the student's GitHub remote, deployment, report and individual review.

## Code map

| File | Purpose |
| --- | --- |
| `app.py` | Flask factory, routes, sessions, CSRF, owner checks and booking transaction |
| `validation.py` | Input validation and local-time-to-UTC slot generation |
| `storage.py` | Locked JSON read/modify/write with atomic file replacement |
| `run.py` | Local demo runner with debug disabled and a temporary session key |
| `serve.py` | Optional single-process Waitress runner with environment configuration |
| `templates/` | Jinja-rendered HTML, labels and error messages |
| `static/css/styles.css` | Responsive styles, focus states and mobile layouts |
| `static/js/app.js` | Progressive enhancement; server remains authoritative |
| `tests/test_app.py` | Automated integration, security and concurrency tests |
| `AI_LOG.md` | Honest AI contribution and review notes |

## Data and security decisions

The first run creates `instance/data.json`. Nothing in `instance/` is included in Git or this distribution. The file is outside the public static directory. Passwords are hashed; client names/emails are stored in plaintext in the local JSON file and visible to the relevant photographer. Use fictional data for the milestone.

Events own slots; bookings refer to an event and slot. Each booking stores its price at the time of booking, in integer cents. Form-supplied prices and owner IDs are ignored. The owner can update title, description, location, displayed price and publication status. Schedule times remain fixed after creation so existing reservations cannot silently move.

Dates are entered in America/Toronto, the time zone used for Montréal. Slot timestamps are stored in UTC and displayed in Montréal time. Ambiguous or nonexistent daylight-saving transition times are rejected. An event must be in the future, at most 366 days ahead, on one calendar day, and contain at most 48 slots.

All writes use POST and a session-bound CSRF token. Templates escape user text. Responses set a Content Security Policy and other basic security headers. Session cookies are signed, not encrypted: the app stores identifiers and CSRF/receipt permissions in them, never passwords or client contact details. Cookies use HttpOnly and SameSite=Lax; Secure must be enabled when deployed over HTTPS.

One `RLock` protects the entire availability-check-and-booking-write operation inside one server process. A temporary file is flushed and atomically replaces the original file. This prevents simultaneous threads in **this process** from reserving the same slot. It does not coordinate multiple server processes or machines. Atomic replacement is not a backup strategy.

Cancelling a booking deletes that booking and frees its future slot. There is no undo. Deleting an event is blocked until its bookings are cancelled. Malformed JSON is reported as unavailable instead of silently erasing data.

## Verification

```powershell
# Windows, after creating .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

```bash
# macOS / Linux
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

Tests use temporary data and fictional accounts. See `VERIFICATION.md` for the actual checks performed and their limits. Test results do not replace a rehearsal in your own browser.

## Optional deployment setup

Deployment is not included in this milestone package. `run.py` is for localhost only. `serve.py` uses one Waitress process with four threads, preserving the storage-lock assumption.

Set a strong persistent `SECRET_KEY` through the host's environment settings. Generate one locally with `python -c "import secrets; print(secrets.token_hex(32))"`; do not commit it. Also configure `DATA_PATH` to an absolute file on persistent storage, `PORT` to the required port, and `HOST` to the bind interface required by the host. Set `COOKIE_SECURE=1` when visitors use HTTPS. Then run `python serve.py` behind the host's HTTPS termination. Do not use multiple workers/replicas with this JSON store.

Before public use, add login/booking abuse protection, a backup policy and an operational privacy/deletion process. This milestone has no rate limiting, email verification, password reset or audit history. It has no payment processing, email sending, customer accounts or calendar integration. Those excluded product features were outside the proposal's scope; deployment hardening remains future work.

## Git and submission

The ZIP contains a local Git repository with actual commits made during this build. Nothing has been pushed to GitHub, and no past work history was fabricated. The AI-generated commits identify the assistant; set your own Git identity for your future reviewed edits. Create the required remote and push your repository yourself, or provide the destination for help. Keep credentials and runtime data out of commits. Do not use the final-submission `final` tag until the actual final freeze.

## Troubleshooting

| Problem | Action |
| --- | --- |
| `No module named flask` | Use the virtual environment's Python and install `requirements.txt` with that same interpreter. |
| `python` / `py` not found | Install Python 3.10+ and reopen the terminal. |
| Port 5000 already in use | Stop the older demo terminal with Ctrl+C; run one copy only. |
| Browser says connection refused | Keep the server console open and confirm it prints `Running on http://127.0.0.1:5000`. |
| Form expired | Reload the page; a server restart with the temporary key invalidates old sessions/forms. |
| Account still exists after restart | Expected: data persists. Sign in with the same account. |
| No morning slots in sample | Expected: sample sessions are from 14:00–17:00. Select All day or Afternoon. |
| Sample does not appear publicly | Ensure the event is Published and its date is still in the future. |
| Storage unavailable | Stop the app and inspect/restore the local JSON from your own backup; do not delete live data as a repair shortcut. |

For a clean fictional rehearsal only: stop the server, move `instance/data.json` to a backup filename, and restart. A new empty file is created. Do not do this with real client data.
