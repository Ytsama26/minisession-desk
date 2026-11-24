# Milestone verification record

Checked by the assistant on November 24, 2026, with Python 3.12. This records completed checks, not a guarantee that the application is production-ready.

| Check | Observed result |
| --- | --- |
| Automated Flask tests | **27 passed** in 3.25 seconds after the CSRF correction. |
| Concurrent booking test | Six separate clients attempted the same slot: one success, five conflicts, one stored booking. |
| Authentication and authorization | Registration/login/logout, password hashing, duplicate emails, CSRF, cross-owner access and private receipts passed. |
| Validation and persistence | Invalid event/booking input, booking-price integrity, cancellation, persisted data after app recreation, DST rejection and corrupt-file handling passed. |
| Live HTTP server | Started single-process Waitress on localhost; registered an account, created a sample event, booked as a guest, read the receipt and confirmed the private owner record. Temporary test data was removed. |
| Local rendered HTML validator | **14 rendered pages, zero HTML errors.** Templates were rendered through Flask; validation ran locally without uploading any pages. |
| HTML warning mode | Three advisories remain concerning native date/time input support. Semantic warnings about an aria-label and empty-slot articles were corrected. |
| JavaScript syntax | Node syntax check passed. |
| JavaScript DOM checks | JSDOM checks passed for live slot count, time filtering, empty-filter message, selection summary, clearing a hidden selection and rejecting a cancelled confirmation. |

The 14 validated pages/states were empty home, populated home, login, registration, privacy, 404, empty dashboard, populated dashboard, create event, edit event, public booking, receipt, owner management and duplicate-booking error.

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

Add the date, device/browser and actual results after you complete this rehearsal. Do not describe this checklist as completed until it is.
