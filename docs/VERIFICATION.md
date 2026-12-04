# Verification record

Historical baseline: AI-assisted application verification completed on **December 1, 2026**, on Linux with Python 3.12. The automated checks used temporary fictional data. Existing user records were not reset or published.

| Check | Observed result |
| --- | --- |
| Server tests | **114 passed** in the final run after the host-error fix. |
| Same-slot race | Six clients competed for one slot: one accepted, five conflicts, one stored booking. |
| Cross-event race | Two overlapping events owned by one photographer: one accepted, one conflict. Gaps, pending mobile holds, cancellation and independent owners also tested. |
| Ownership and input | Event/slot/booking authorization, private receipts, CSRF, XSS escaping, bad dates/times, DST, hashed passwords and secure-cookie/host configuration passed. |
| Travel integrity | Signed quote expiry/session/address/policy binding, tampering, rounding, owner review, changed-address/total approvals and malformed map responses passed. |
| JSON and backups | Restart persistence, record/reference corruption returning 503 without reset, backup validation and refusal to overwrite passed. |
| HTML | **22 rendered page states, zero reported HTML errors**, using a local validator. |
| DOM | **45 assertions passed** against four actual rendered page states, including schedule preview, time filtering, private mobile review, quote invalidation and stale-response rejection. |
| Live Waitress HTTP | Health, registration, event publication, booking with comments, duplicate conflict, owner visibility and receipt isolation passed through a real local HTTP server. |
| Live road service | Public-address Montréal → Trois-Rivières lookup returned **138.5 km**, outside the free area. At $0.75/km: **$103.88 travel**, **$178.88 total** for a $75 session. This is an observed route, not a fixed guarantee for all addresses. |
| Report and slides | Four-page report and three-slide deck rendered and visually reviewed. |
| GitHub publication | Public repository read access verified; original project history preserved. |

A new host allowlist test initially found that rendering a normal error page after Host rejection tried to build links without a URL adapter. The error handler now returns a simple 400 response in that case; the regression passes.

## Public deployment: December 3, 2026

Live URL: **https://yedidiat.pythonanywhere.com/**. PythonAnywhere Beginner plan, Python 3.12, one WSGI worker, private settings and persistent JSON outside the checkout. No paid resources were selected.

| Hosted check | Observed result |
| --- | --- |
| HTTPS and health | Home and `/health` returned 200; health reported `ok`. HTTP redirected to HTTPS with 302. |
| Cookies and headers | Secure, HttpOnly, SameSite=Lax cookies; CSP, DENY frame policy and nosniff headers verified. |
| Working booking flow | Two fictional owners registered; fixed and client-location events published; both types accepted a booking with private comments. |
| Conflict and privacy | A stale second booking returned 409; another session could not open the receipt; another owner received 404 for management; public pages omitted client details; invalid CSRF returned 400. |
| Automatic travel | Montréal address: $0 travel, $75 total. Public Trois-Rivières address: 138.5 km, $103.88 travel at $0.75/km, $178.88 total. Unknown address returned a clear error. |
| Restart persistence | After reloading the PythonAnywhere web worker, a fresh login worked and the same events, bookings and private comments remained. |
| Desktop browser | Home layout inspected in Chrome. Entering addresses automatically updated the matched address, distance and price; the morning/all-day filter updated the available-time list. |

The route check used public municipal addresses: 275 Rue Notre-Dame Est, Montréal, and 1325 Place de l'Hôtel-de-Ville, Trois-Rivières. Photon supplied resolved addresses; the hosted OSRM endpoint was `router.project-osrm.org`. Distances are observed results, not guarantees for other addresses. Temporary verification events and bookings were removed after testing.

## Booking email follow-up: December 3, 2026

Historical email baseline, before the revised final submission.

- **135 server tests passed**, including 21 new email cases with a fake SMTP transport. These verify the actual sender/recipient and reply address, TLS before authentication, saved bookings before sending, no JSON lock during SMTP, pending/revised/confirmed messages, recipient validation, failure handling, owner/CSRF checks, resend cooldowns and duplicate suppression. No real client mail was sent by automated tests.
- **22 rendered HTML states passed** with zero reported issues. The unchanged JavaScript's **45 DOM assertions passed** using the existing local test dependency installation.
- Live SMTP authentication over TLS succeeded after private sender authorization. The settings were saved outside the repository and activated by a web-worker reload.
- A booking submitted through the live public form generated a confirmation, and the receipt reported a successful send. The received message was independently located in the destination mailbox. Its sender, recipient, booking reference, session, date, Montréal time, location, CAD price and reply address matched the booking. The message explicitly said no payment had been collected. This verifies one real delivery; future delivery still depends on the provider and recipient filters.

## Revised submission verification: December 3, 2026

The email-connection and Google-login changes are included in the revised submission. The earlier results below are historical baselines.

| Current check | Observed result |
| --- | --- |
| Server regressions | **201 passed** on Python 3.12, using temporary fictional data and fake provider calls. |
| Rendered HTML | **29 page states, zero reported issues**, including configured Google login/register and email settings. |
| DOM | **52 assertions passed against five rendered states**; callback credentials use a CSRF-protected POST rather than a URL. |
| Google checks | Real locally signed JWTs exercise signature, audience, issuer, expiry and nonce verification; account linking requires an existing password and replay attempts fail. This is not a live Google consent test. |
| Sender checks | Encrypted storage, mailbox verification, TLS/public-host checks, ownership, send failures, cooldowns and disconnect/callback races are covered. Microsoft calls are simulated. |
| Hosted update | The updated files were installed with a private rollback backup. Booking JSON, encrypted email settings and private configuration hashes were unchanged by deployment. The sign-in page loaded after reload. |
| Provider configuration | Google public certificates are reachable from the free host. Google client registration is incomplete, so Google login is hidden. Microsoft/unsupported SMTP choices are hidden. |
| Mail state | A real Gmail self-test and client confirmation were received earlier. The vault subsequently showed no connected sender before the latest code update; it was preserved without re-importing disconnected credentials. Reconnect privately and confirm receipt before a new live email demonstration. |
| Documents | Revised report rebuilt to exactly four pages and all four rendered pages visually checked; the existing three-slide deck was inspected and remains usable. |
| Source hygiene | Delivery excludes private data, vaults, keys, environment files, dependency directories and Git internals. The ignore rules explicitly cover common sender-secret filenames. |

No account passwords, provider credentials, client addresses or real booking data are included in the submission package.

## Repeatable checks

Run these commands from the repository root with the project's virtual-environment Python:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Optional HTML check (requires Java):

```bash
python -m pip install -r requirements-validation.txt
python scripts/check_rendered_html.py
```

Optional DOM check (requires Node):

```bash
npm install --no-save --package-lock=false jsdom@26.1.0
node tests/check_dom.cjs
```

The DOM script invokes `python` by default. Set the `PYTHON` environment variable to your virtual-environment interpreter if needed. Node/jsdom are testing tools, not runtime requirements for the app. `node --check static/js/app.js` checks JavaScript syntax.

Rebuild the report after updating verified URLs:

```bash
python -m pip install -r requirements-report.txt
python scripts/build_report.py --repo-url YOUR_VERIFIED_REPOSITORY_URL --live-url YOUR_VERIFIED_HTTPS_URL
```

Replace the URL placeholders with actual verified URLs. The builder rejects a report that is not exactly four pages. Inspect the regenerated PDF before submission.

## Limits and rehearsal still required

- Desktop Chrome checks are described above. A full mobile-viewport, keyboard-only and screen-reader review remains pending. DOM assertions and HTML checks do not replace those reviews.
- The Windows launcher has not been executed on Windows in this workspace. Rehearse on the presentation computer.
- The optional public deployment and hosted restart checks passed. Docker was not used or built. The TA's November 26 announcement makes deployment optional for bonus points. Moodle submission is a separate required step.
- The storage tests cover one process. There is no multi-process, scale, comprehensive penetration-test or production-readiness claim.
- Public map services can be unavailable, incomplete or imprecise. Check matched addresses; never substitute invented distance when demonstrating an outage.

On the actual device, complete the nine-minute flow in FINAL_PRESENTATION.md, test Tab/focus and a narrow viewport, and restart to verify local persistence. If pursuing the optional deployment bonus, also run the hosted checks in DEPLOYMENT.md. Record the real date, device and results after performing them.
