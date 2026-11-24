# Milestone verification record

Checked by the assistant on November 24, 2026, with Python 3.12. This records completed checks, not a guarantee that the application is production-ready.

| Check | Observed result |
| --- | --- |
| Automated Flask tests | **60 passed** in 7.67 seconds after the location/comments update. |
| Concurrent booking test | Six separate clients attempted the same slot: one success, five conflicts, one stored booking. |
| Authentication and authorization | Registration/login/logout, password hashing, duplicate emails, CSRF, cross-owner access and private receipts passed. |
| Validation and persistence | Invalid event/booking input, booking-price integrity, cancellation, persisted data after app recreation, DST rejection and corrupt-file handling passed. |
| Live HTTP server | Started single-process Waitress; created a mobile event, submitted a $165 request with comments, changed distance as owner, accepted the $180 revised quote as client, and verified the owner record. Public pages contained neither address nor comments. Temporary test data was removed. |
| Local rendered HTML validator | **19 rendered pages, zero HTML errors.** Templates were rendered through Flask; validation ran locally without uploading any pages. |
| HTML warning mode | Three advisories remain concerning native date/time input support. Semantic warnings about an aria-label and empty-slot articles were corrected. |
| JavaScript syntax | Node syntax check passed. |
| JavaScript DOM checks | JSDOM checks passed for fixed/mobile field switching, required fields, city normalization, free-area pricing, one-way/round-trip estimates, cent rounding, invalid distance, review totals, live slot count, time filtering and selection summary. |
| Quote integrity and privacy | All 82 municipalities tested as free; malformed distances and policies rejected; forged totals/status ignored; foreign-owner reviews blocked; stale quote approvals rejected; declined quotes reopened slots. |
| Upgrade compatibility | Old events and bookings remain readable; original generated demonstration wording is removed without resetting accounts/bookings. |

The 19 validated pages/states were empty home, populated home, login, registration, privacy, 404, empty dashboard, populated dashboard, create event, edit event, public booking, receipt, owner management, duplicate-booking error, mobile booking, pending travel receipt, owner travel review, mobile management and revised quote awaiting client approval.

## Important limits

- A real graphical browser could not reach this workspace's localhost server. No completed visual browser review, mobile viewport review, keyboard-only review or screen-reader review is claimed.
- JSDOM checks evaluate actual DOM behavior; they do not test CSS layout, browser-native form validation or visual appearance.
- The Windows launcher was written for Windows but was not executed on Windows here. Python server behavior was tested on Linux. Run and rehearse on the actual demo computer before presenting.
- The tests cover the one-process storage design. There is no claim of safety across multiple worker processes or machines, comprehensive penetration testing, scale testing or deployment verification.

## Repeatable checks

Install `requirements-dev.txt` in the project's virtual environment and run:

```bash
python -m pytest -q
```

Use your virtual environment's Python path as shown in README. Tests use temporary files, so your local demo records are not changed.

For the optional HTML check, install `requirements-validation.txt` and a Java runtime, then run:

```bash
python scripts/check_rendered_html.py
python scripts/check_rendered_html.py --warnings
```

The first command reports errors only. The second reports advisories too and exits nonzero when advisories are present. Java and html5validator are unnecessary for running the app.

## On-computer rehearsal still to complete

1. Start the server from the extracted folder and open its localhost URL.
2. Register a fictional account; create an event and check the live slot count.
3. Book in a private window; verify the owner's record and the disabled booked slot.
4. Use a stale second tab to try booking the same slot; expect the conflict message.
5. Edit details, cancel a fictional booking and delete an empty demo event.
6. Resize the browser to a narrow screen and test navigation/form focus with Tab.
7. Stop and restart the app; sign in again and verify saved records remain.
8. Create a client-location event; try Terrebonne (free) and Québec at 120 km with a $0.75/km rate. Check $75 versus $165 totals for a $75 one-way-policy session.
9. Correct the distance as the photographer to 140 km; refresh the client's booking page and accept the $180 quote. Check that comments and the venue remain private.

Add the date, device/browser and actual results after you complete this rehearsal. Do not describe this checklist as completed until it is.
