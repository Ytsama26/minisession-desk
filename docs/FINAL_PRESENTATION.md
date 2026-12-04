# Final presentation and code defense

Use the **five-minute plan** for the shorter demo slot you were given. The course outline describes an 8–10 minute defense, so a nine-minute alternative is retained below. Both show a running application, an edge case, a security measure and 2–3 supporting slides. Slide deck: https://chatgpt.com/space/page_c1fbe578b32c8191abed7f5ee78492b0 . It has three slides; export a local PPTX from its UI if needed.

## Before the session

The TA's November 26, 2026 announcement confirms that online deployment is optional for bonus points. The free hosted application is **https://yedidiat.pythonanywhere.com/**. Demonstrating the running local application remains valid; code questions are required. Keep the local copy ready. The hosted version has separate accounts and records, so create your presentation account and events there before the session.

Start the app and check it on the actual presentation computer. Use two separate browser sessions: owner in a normal window, client in incognito. Create an event at a future date and keep two client tabs on its public form. Prepare a second owner for the ownership demonstration. Use fictional data. Keep source files open in an editor. If mobile routing is unavailable, demonstrate its clear failure state and use fixed-venue booking for the main working flow; do not invent a route result.

## Five-minute sequence

Prepare the future event, owner account and two client tabs beforehand; do not spend the slot creating accounts.

| Time | Action and explanation |
| --- | --- |
| 0:00–0:25 | Slide 1: the photographer publishes times; clients reserve a session and provide private instructions. |
| 0:25–1:25 | Show the running owner dashboard and public event; filter times and submit a booking with comments. Show the receipt and owner record. |
| 1:25–2:05 | Submit the stale second tab for the same time. Show the conflict and explain that the server checks availability inside a locked transaction. |
| 2:05–2:40 | In a second photographer's session, open the first owner's Manage URL. Show 404 and explain per-user authorization. |
| 2:40–3:20 | Show the prepared client-location event and automatic address/price update. Explain pending review and approval of changed terms. |
| 3:20–4:00 | Slide 2: browser, Flask and JSON; explain one-process storage and separate provider calls. |
| 4:00–5:00 | Slide 3 and code: point to public_event, owner_conflict and transaction. Explain the double-booking fix, signed price checks and current limitations. |

Email is an optional short addition only after connecting the sender and confirming a test receipt. Do not spend the five minutes setting up provider accounts. Google sign-in is not active until the operator configures its client ID.

## Nine-minute sequence

| Time | Action and explanation |
| --- | --- |
| 0:00–0:40 | Slide 1: explain the photographer/client problem and the useful booking flow. |
| 0:40–2:00 | Sign in; create a session day. Change duration/gap and show the live slot preview. Publish and open its public URL. |
| 2:00–3:20 | In the client window, filter times, select one, add name/email/private comments and book. Show the receipt; refresh owner Manage to see it. |
| 3:20–4:10 | Submit the stale second tab for that same slot. Explain the friendly conflict and why the server must check again. |
| 4:10–5:00 | Sign in as the second photographer and try the first owner's Manage URL. Show 404 and no private client details. |
| 5:00–6:00 | Show a client-location event. Enter a complete address; explain matched-address confirmation, automatic driving distance and free/outside pricing. Explain pending review and approval of changed quotes. |
| 6:00–6:45 | Demonstrate owner edit of an empty slot or contact detail, then cancellation reopening a slot. |
| 6:45–7:40 | Slide 2: explain browser → Flask → JSON, with mapping services called separately. Point to the four JSON arrays without showing real customer data. |
| 7:40–9:00 | Slide 3 and code: show public_event, owner_conflict and JsonStore.transaction. Explain one-process locking, atomic replacement, integer cents and the named IDOR protection. State limitations and actual deployment status. |

## Code anchors

| Topic | Where to look | Explain in your own words |
| --- | --- | --- |
| Authentication | app.py: register, login, login_required | Passwords are hashed, user ID is in a signed session, login resets the session. |
| CSRF | app.py: load_user_and_check_csrf | Every POST must match the current session token. Byte comparison handles malformed Unicode safely. |
| Ownership / IDOR | app.py: owned_event, owned_slot | An ID in the URL is not permission; the signed-in owner must match. |
| Booking race | app.py: public_event; storage.py: transaction | Reload, check and append all happen under one lock. A second request sees the first write. |
| Cross-event conflict | scheduling.py: overlaps, owner_conflict | Half-open time intervals plus each event's gap; only the same photographer is blocked. |
| JSON reliability | storage.py: _save; data_integrity.py | Validate records, write/fsync a temporary file, then replace; do not silently reset broken data. |
| Travel integrity | routing.py; travel.py; app.py: verified_address_quote | Address → coordinates → road distance; server computes cents and verifies signed, expiring terms. |
| JavaScript | static/js/app.js | Schedule/time DOM changes; address changes clear old quotes and stale responses cannot replace newer ones. |
| Time zones | validation.py: to_utc | Input/display is Montréal; storage is UTC; ambiguous/nonexistent DST local times are rejected. |

## Likely questions

**Why JSON?** It is a course constraint and enough for this small single-process MVP. An RLock coordinates threads, not multiple processes. For a larger service, reconsider transactional storage with course approval.

**Why not trust the price in the browser?** Users can edit form fields or send requests directly. The server verifies a signed quote bound to the exact session/address/policy and recomputes the amount.

**Why can a mobile booking be pending?** A map route prices distance but does not prove the photographer can reach every venue between sessions. The owner checks feasibility; changed terms need approval.

**What is IDOR?** Accessing another user's object by substituting its ID. The server checks owner_id on every private event, slot and booking action; the UI alone is not security.

**What happens on a corrupt file or map outage?** A handled error. Existing storage is not reset and the app does not invent free travel.

**What remains limited?** One process, provider availability/accuracy, manual feasibility review, no payments/reset flow, no general rate limiting, session-bound receipts and pending reservations with no automatic expiry. Email requires the photographer's connected sender; check a real inbox before claiming delivery works. Google login has tested code but is hidden until a client ID is configured and the real consent flow is verified. Deployment and graphical rehearsal must be described truthfully.

## Practice one small live change

Try changing the comments limit from 1,000 to 800. Locate the server validation in travel.py and app.py's booking-edit route, both relevant textarea maxlength attributes, the displayed help text, and regression tests. Explain why changing only HTML is insufficient. Revert the practice change unless you intentionally want the new product behavior; do not leave mismatched limits in the submission.

Use the [AI collaboration log](../AI_LOG.md) to explain the assistance used and the requirements and corrections you requested. Practise running and modifying the code so you can explain its behavior in your own words.
