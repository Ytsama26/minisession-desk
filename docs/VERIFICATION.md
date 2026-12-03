# Final verification record

AI-assisted application verification completed on **December 1, 2026**, on Linux with Python 3.12. The automated checks used temporary fictional data. Existing user records were not reset or published.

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

- No successful graphical app/browser, mobile viewport, keyboard-only or screen-reader review is claimed. DOM assertions and HTML checks do not test CSS rendering or native browser validation.
- The Windows launcher has not been executed on Windows in this workspace. Rehearse on the presentation computer.
- Docker image build, optional public deployment and hosted-storage restart checks have not been completed. The TA's November 26 announcement makes deployment optional for bonus points. Moodle submission is a separate required step.
- The storage tests cover one process. There is no multi-process, scale, comprehensive penetration-test or production-readiness claim.
- Public map services can be unavailable, incomplete or imprecise. Check matched addresses; never substitute invented distance when demonstrating an outage.

On the actual device, complete the nine-minute flow in FINAL_PRESENTATION.md, test Tab/focus and a narrow viewport, and restart to verify local persistence. If pursuing the optional deployment bonus, also run the hosted checks in DEPLOYMENT.md. Record the real date, device and results after performing them.
