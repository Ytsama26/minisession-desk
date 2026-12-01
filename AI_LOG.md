# AI assistance and review record

Updated December 1, 2026. This records actual assistant work and user-directed corrections. It does not claim the student personally wrote, tested or reviewed code when that has not been established. This is a solo project; a two-student contribution split is not applicable.

The user said no code existed and requested implementation. The assistant generated the Flask application, HTML/CSS/JavaScript, tests and documentation. Commit authors identify AI assistance, and no earlier student development history has been fabricated.

The following are five representative examples. Prompt summaries are paraphrases except text explicitly quoted. The full implementation and regression checks are available for inspection.

| Example | Prompt or review context | Output | Correction / decision and reason |
| --- | --- | --- | --- |
| 1. Executable milestone | User: “I didn't do any coding, you have to do it.” A working application and code walkthrough were required. | Flask routes, sessions, JSON persistence, public booking and owner dashboard. | Kept a small, readable Flask/JSON architecture aligned with the chosen proposal, with named functions for explanation. No Swagger-only substitute. |
| 2. Malformed CSRF token | Assistant tested unexpected form values. | An initial string comparison raised TypeError on non-ASCII input. | Changed constant-time comparison to UTF-8 bytes. Regression test now expects a handled HTTP 400, not a server crash. This was an assistant-discovered/fixed bug. |
| 3. Private comments and mobile venues | User asked to remove demo wording, add additional information and support client-chosen venues with free Greater Montréal travel. | Fixed/client venue modes, private notes, pricing snapshots and a location-review workflow. | Kept notes private and escaped; a revised total or address requires client approval. Removed presentation wording from product pages. The first travel version still used client-entered distance. |
| 4. Automatic distance correction | User explicitly said the client must not enter kilometres and price should update from the address. | Photon geocoding, OSRM road distance, automatic DOM updates and server-signed quotes. | Replaced manual distance/municipality fields. Rejects ambiguous/failed lookups rather than inventing distance; confirms the matched address; binds quotes to session, address and policy; ignores forged totals. Provider failures and stale responses are tested. |
| 5. Final scope audit | User requested comparison with course PDFs and fixes for missing requirements. | Requirement matrix, report, slides and code audit. | Found same-slot protection did not prevent cross-event overlaps. Added owner-wide overlap/gap checks inside the lock, slot controls, booking editing, record guards and deployment instructions. A new host-header test exposed an error-page URL-generation crash; handled rejected hosts without rendering navigation. No live deployment or student review was invented. |

## Completed assistant verification

See VERIFICATION.md for the current dated results. Tests use temporary fictional data. DOM tests exercise rendered templates, while HTML validation checks markup. These do not substitute for a real browser/device rehearsal or a deployed-server check.

## Student review still required

Before submission, run the project, inspect each function used in the walkthrough and explain the data/security/concurrency design in your own words. Add only the work you actually review, change or test. Be prepared to disclose that AI generated much of the implementation and to demonstrate your own understanding. The final report uses this same honest attribution.
