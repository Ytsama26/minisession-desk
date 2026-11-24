# MiniSession Desk

SOEN 287 · Team Groundbreaker · Solo project · Milestone build, November 24, 2026.

A scheduling app for independent photographers. A photographer offers sessions at a fixed venue or travels to a client's chosen location. Visitors reserve a time, provide private comments and see travel pricing without creating an account. The owner manages events, reservations and travel reviews in a private dashboard.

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
2. Click **Use portrait template** in the dashboard. This creates an event three days ahead, with six bookable slots and no client data. You can also create an event manually.
3. Copy its public booking-page URL into an incognito/private window.
4. Choose a time and book with `Alex Example` and `alex@example.test`. Add a comment such as “Please bring a portable backdrop.”
5. Return to the owner window, refresh Manage, and see the booking.
6. Edit the event, cancel the booking, and verify that its time becomes available again.

The decorative schedule on the home-page hero is clearly marked Preview. The event cards beneath it, dashboard records and booking forms use the actual server data.

Read **`DEMO_GUIDE.md` next** for a 9-minute-30-second presentation, a setup checklist, likely questions and code pointers.

## Client locations, comments and travel fees

When creating or editing an event, choose **At a fixed venue** or **At the client's chosen location**. Mobile services require a public starting point, a per-kilometre rate and a one-way/round-trip choice. The form suggests CAD $0.75/km; this is an editable example, not a regulated or recommended industry rate. Session lengths can be 5–720 minutes, with 0–240 minutes between appointments.

The free area is defined as the [CMM's 82 municipalities](https://cmm.qc.ca/a-propos/territoires-et-municipalites/), checked November 24, 2026. This is an explicit product definition of Greater Montréal, not a distance radius or the larger census metropolitan area. Montréal, Laval, Longueuil, Terrebonne and Mascouche are included. A destination outside the list requires a road distance from the published starting point. For a Montréal borough, clients should enter Montréal.

The visitor enters the venue/address, municipality and (outside the free area) one-way road distance. The UI updates the estimate immediately; Python independently recalculates it. **Road distance is entered manually, not obtained from a map API.** No address is transmitted to a mapping service. The photographer must verify the address, municipality, driving distance and travel feasibility.

| Example: $75 session, $0.75/km | Travel fee | Total |
| --- | --- | --- |
| Greater Montréal municipality | $0 | $75 |
| Outside the area, 120 km one way, one-way policy | $90 | $165 |
| Outside the area, 120 km one way, round-trip policy | $180 | $255 |

For an outside destination, the **full distance from the starting point** is billed; the distance within the free area is not subtracted. Distance has at most one decimal place, monetary amounts use integer cents, and fractional cents round half up. The rate, base price and location are copied into each reservation so later edits do not change old terms.

Fixed-venue bookings confirm immediately. Client-location bookings reserve the slot with status `pending_review`. The owner opens **Review location** and checks/corrects the municipality and road distance. If the total remains the same, the booking confirms. If it changes, status becomes `awaiting_client`: the client must refresh their private booking page and accept or decline. Declining cancels the reservation and releases the slot. Quote revision numbers reject stale approvals. Nothing sends an email or charges money.

Comments are optional, limited to 1,000 characters, escaped when displayed, and visible only on the client's session-bound booking page and the owning photographer's private pages. They are never included on the public event page. Pending requests hold their slots until resolved or cancelled; there is no automatic expiry or automatic travel-time scheduling.

## Upgrade from the first package

1. Stop the old server with Ctrl+C and keep a backup of its folder.
2. Extract this updated ZIP into a separate folder.
3. Copy your old `minisession-desk/instance` folder into the new `minisession-desk` folder **before starting it**. This preserves `data.json`, including accounts and bookings. Do not share this file publicly.
4. Run the new launcher and sign in with your existing account. A new virtual environment may be installed on first launch.

Existing events without a location mode behave as fixed-venue sessions, and existing bookings without new fields remain readable. The app removes the exact old generated demonstration sentence from the original portrait-template description; it does not rewrite custom descriptions. Do not run the old and new servers against the same data file simultaneously. The ZIP itself contains no runtime data.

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
| `travel.py` | Free-area municipality list, integer distance pricing and saved booking terms |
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

Events own slots; bookings refer to an event and slot. Each new booking stores its location, base price and travel policy. Form-supplied prices, fee totals, owner IDs and booking status are ignored. The owner can update event details and location/travel settings for future reservations. A revised travel quote requires the client's approval when its total differs from the initially submitted estimate. Schedule times remain fixed after creation so existing reservations cannot silently move.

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
| No morning slots in portrait template | Expected: these sessions are from 14:00–17:00. Select All day or Afternoon. |
| Event does not appear publicly | Ensure the event is Published and its date is still in the future. |
| Booking says Location review | The photographer must open its Review location page and verify the request. |
| Quote says Awaiting client approval | Refresh the client's original booking page and accept or decline the revised total. |
| Storage unavailable | Stop the app and inspect/restore the local JSON from your own backup; do not delete live data as a repair shortcut. |

For a clean fictional rehearsal only: stop the server, move `instance/data.json` to a backup filename, and restart. A new empty file is created. Do not do this with real client data.
