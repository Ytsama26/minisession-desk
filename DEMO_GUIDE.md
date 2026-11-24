# MiniSession Desk — milestone demo

**Tuesday, November 24, 2026 · 3:20–3:35 PM · Montréal time.**

Maximum 10 minutes presenting; leave the remaining time for questions. Aim to finish your prepared walkthrough by **3:29:30 PM**. The instructor said questions are based on the Course Project Outline and that a running application plus a code walkthrough are required. This guide is tailored to that outline; it cannot predict the exact questions.

## Before the session

- Extract the ZIP, run the app using `README.md`, and complete the entire booking flow once on your own computer. Do this before joining the session.
- Keep the server terminal open. Plug in your laptop and close unrelated windows.
- Use a normal browser window for the photographer and an incognito/private window for the public visitor. Separate ordinary tabs share the same login session.
- Register a fictional photographer account. Use a memorable demo-only password of at least 10 characters; never show a personal password.
- Prepare one published event with six slots and one empty event named `Delete me — demo`. Leave at least two slots unbooked. The **Add a sample event** button is a reliable fallback.
- Open the owner dashboard, the public event page and your editor. Open `app.py`, `storage.py`, `validation.py`, and `static/js/app.js` in the editor before starting.
- Practice finding functions with the editor's search. No need to memorize line numbers.
- For the duplicate-booking example, open the same public event in TWO guest tabs before booking. Select the same available time in both. Keep the second page stale until after the first booking succeeds.
- A second fictional photographer account is optional for Q&A. Its empty dashboard and denied access to the first owner's Manage URL demonstrate isolation.
- Do not install packages, create a virtual environment or explain setup commands during the 10-minute presentation.

The ZIP begins with no accounts, events or bookings. The sample-event action creates real data; it does not bypass the normal persistence or authorization rules.

## Presentation: 9 minutes 30 seconds

| Time | Screen and action | What to explain in your own words |
| --- | --- | --- |
| 0:00–0:35 | Public home page | “MiniSession Desk helps an independent photographer publish a day of short sessions. Visitors choose a time without an account; the photographer manages bookings privately.” |
| 0:35–1:05 | Sign in → owner dashboard | “Photographers register and sign in. The dashboard contains only events owned by the current account.” Use your prepared account. |
| 1:05–2:10 | Create session day | Set a future date, 14:00–17:00, 20 minutes, 10-minute gaps. Change duration to 30 and back to 20 to show the live JavaScript count. Fill title/location and submit. Show six persisted slots. |
| 2:10–3:25 | Public link in private window | Select Morning to show the empty-filter message, then Afternoon. Choose a time and submit `Alex Example`, `alex@example.test`. Show the actual receipt. Explain that payment and email are outside scope. |
| 3:25–4:05 | Owner Manage page, refresh | Point to the saved client, booked time and price. Briefly edit the event title or location. Existing booking prices remain unchanged. |
| 4:05–4:45 | Prepared stale guest tab | Submit the previously selected time. Show “That time was just booked.” Explain the server rechecks availability when writing, even if the page was old. If the page was not prepared, simply show that the booked slot is disabled and describe the tested race case. |
| 4:45–5:15 | Owner Manage / dashboard | Cancel the fictional booking, confirm the prompt, then show its slot reopening. Delete the separate empty `Delete me — demo` event. Do not delete the main demo event. |
| 5:15–6:25 | `app.py` | Show `create_app`, `register`, `login`, `login_required` and `owned_event`. Explain hashes, signed session identifiers and ownership checks. Focus on the lines named below. |
| 6:25–7:35 | `app.py` → `storage.py` | In `public_event`, show slot validation and `with store.transaction()`. Explain check + append under one lock, reload before checking, and atomic replacement. State the one-process limit. |
| 7:35–8:35 | `validation.py` → `static/js/app.js` | Explain server-side validation and UTC storage. Then show `updatePreview` and `filterTimes`, where input/change events update DOM text and visibility. |
| 8:35–9:30 | Back to app | Briefly summarize verified workflow, testing evidence and remaining deployment/report work. State your AI assistance accurately. Invite questions. |

If you fall behind, skip the separate delete example and extended timezone explanation; preserve the working booking flow and the code walkthrough. Do not go beyond 10 minutes.

## Code walkthrough: explain these five ideas

### 1. Request → route → template

Flask receives an HTTP request. `@app.get(...)` or `@app.route(...)` chooses a Python function. That function reads or changes data and uses `render_template` to produce HTML. `templates/base.html` supplies shared navigation, CSS and JavaScript; other templates extend it. A successful form POST redirects to a GET so refreshing the result does not repeat the write.

### 2. Login is different from ownership

`register` validates the form and calls `generate_password_hash`. `login` calls `check_password_hash`. After authentication, `session['user_id']` identifies the account. `load_user_and_check_csrf` loads that account into `g.user` for the current request. `login_required` rejects anonymous access; `owned_event` also checks that the requested event belongs to that user. Merely hiding a button would not protect the server route.

### 3. JSON is the persistent store

`users` contains accounts and password hashes; `events` contains owner IDs and event details; `slots` contains UTC times; `bookings` joins a client to one slot and stores the booked price. UUIDs identify records. `JsonStore.read()` loads fresh data under a lock. `transaction()` locks, loads, yields mutable data to the route, and saves only if the route finishes without an exception.

### 4. Double-booking prevention needs one protected operation

Inside `public_event`, the transaction rereads the event, checks that the slot belongs to it, checks that it is in the future, then checks for an existing booking. Only then does it append a booking. A second thread must wait for the first transaction and therefore sees its saved booking. `_save` writes a temporary file and uses `os.replace` to avoid partially written JSON. **The thread lock works only within one process.** It is not a database transaction or distributed lock.

### 5. JavaScript improves interaction; Python enforces rules

`updatePreview` estimates how many sessions fit; it listens to form `input` events and updates `textContent`. `filterTimes` listens for a select `change`, hides morning/afternoon options, clears hidden selections and updates available-count text. `updateSelection` changes the booking summary. The app still uses server-rendered forms and validates every submitted value even when JavaScript is disabled or a request is forged.

## Likely questions and answer anchors

| Question | Accurate answer |
| --- | --- |
| What is implemented today? | Public browsing and booking, photographer authentication, private event CRUD, slot generation, owner cancellation, JSON persistence and DOM features. |
| What stack did you choose? | Flask/Python, Jinja HTML templates, plain CSS/JavaScript, JSON file storage and signed cookie sessions. No SQL or front-end framework. |
| Where is CRUD? | Create in `new_event`, read in `dashboard`/`manage_event`, update in `edit_event`, delete in `delete_event`. All use owner checks. |
| Are passwords encrypted? | They are salted one-way scrypt hashes through Werkzeug, not reversible encryption. `check_password_hash` verifies a candidate. |
| What is in the cookie? | Signed session identifiers, CSRF token and receipt permissions. A signature detects tampering; it does not hide the cookie contents. No password or client contact details are stored in it. |
| What if I change an event ID in the URL? | The server checks the owner; another owner's private event returns 404. Public booking URLs expose only published event details and availability. |
| Why CSRF tokens? | To reject a state-changing form submission that lacks this browser session's random token. Every POST is checked, including login and logout. |
| How do you prevent XSS? | Jinja auto-escapes user content in HTML templates; client-side updates use `textContent`; a restrictive Content Security Policy provides another layer. There is no raw user HTML feature. |
| What if JavaScript validation is bypassed? | Python independently validates fields, limits, dates, ownership, status and availability before persistence. HTML/JS checks improve usability only. |
| Two users select the same slot? | One protected check-and-write succeeds; the next gets HTTP 409. The automated test sent six concurrent requests and got one success. This guarantee assumes one process. |
| Why integer cents? | Prices persist without floating-point rounding; each booking retains its original price. The UI formats cents as CAD. |
| What happens on restart? | JSON records remain. With `run.py`'s temporary key, sessions expire, so users sign in again. Production requires a persistent secret set outside source. |
| Why UTC? | UTC timestamps are unambiguous in storage. Inputs/display use Montréal's time zone. Ambiguous/nonexistent clock-change times are rejected. |
| Why cannot the schedule be edited? | To avoid moving already reserved slots. Details and publication status can change; create a new event for different hours. |
| What is missing? | Deployment, the final report and student-owned GitHub remote still need completion. No rate limiting, password reset, email verification or backups yet. Payments/emails/calendar integration were excluded from scope. |
| Can this scale to multiple servers? | Not safely with the current in-process lock and shared JSON. Keep one process; a future design needs storage and coordination appropriate to multiple workers. |
| Did AI help? | Yes. The assistant generated this milestone implementation, tests and notes. Explain your actual review and understanding; do not claim you personally wrote or tested parts you have not reviewed. `AI_LOG.md` records assistance. |
| How did you test? | The supplied verification record identifies actual automated results. Separately describe the browser rehearsal you personally complete; that rehearsal is not already claimed in the record. |

## Safe live-code practice

Practice this before the demo: in `static/js/app.js`, change the selected-time prefix from `Selected:` to `Your session:`. Save, refresh the public event page, and select a slot. Explain the `change` listener and `textContent`. This is a small observable DOM change; it does not prove a backend rule changed.

If asked to change a business rule, explain all affected layers before editing. For example, changing maximum slots requires the limit in `validation.py`, the JS preview, UI explanatory text and the relevant test. Do not change authentication or data-locking logic blindly during the presentation.

## Two optional opening/closing slides

Slides are secondary to the live app. If you use slides, these are enough:

**Slide 1 — MiniSession Desk**

Independent photographers → publish mini-session days → clients reserve a time. Owner has a private dashboard. Flask + HTML/CSS/JS + JSON. Milestone: demonstrate one complete booking flow.

**Slide 2 — Implementation and next steps**

Working: authentication, ownership checks, event CRUD, slot booking/cancellation, DOM filtering, persistent JSON. Verified: server tests and rendered HTML checks. Remaining: browser rehearsal, GitHub remote, deployment/hardening and final report. Single-process storage is a deliberate limitation.

Change “remaining browser rehearsal” to “rehearsed locally” only after you have actually done it.
