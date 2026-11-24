# AI assistance and review record

Date: November 24, 2026. This record describes assistant work in this session, not student actions that have not happened.

## Scope and authorship

The user said no code existed and requested implementation for the milestone demo. The assistant used the course outline and MiniSession Desk proposal to generate the Flask application, templates, styles, JavaScript, tests, startup scripts and presentation notes. No earlier development history is claimed. Local commits were created during this work and identify the AI assistant; no GitHub remote was created or pushed.

The following prompt descriptions are summaries of the task and review steps, not invented verbatim user quotations. Only the original request in entry 1 is quoted verbatim.

| Example | Prompt / task context | Output and review decision | Evidence / limitation |
| --- | --- | --- | --- |
| 1. Initial implementation | User: “I didn't do any coding, you have to do it.” The user also specified the 10-minute presentation limit. | Generated a working Flask/JSON application following the selected proposal. Kept dependencies small and business logic in named functions to support explanation. | Full application code; course-requirement mapping in README. Student understanding still needs personal review. |
| 2. Security review and actual bug fix | Assistant reviewed unexpected form inputs after the initial tests passed. | A new test sent a non-ASCII CSRF token. `hmac.compare_digest` on strings raised TypeError. Changed the comparison to UTF-8 bytes; invalid tokens now receive HTTP 400. | The regression test failed before the change, then passed. See `test_non_ascii_csrf_token_is_rejected_without_crashing` and the separate fix commit. |
| 3. HTML semantics correction | Assistant ran the local Nu HTML validator against rendered pages. | Initial output warned that a generic div had an aria-label and that empty-slot articles lacked headings. Added `role="group"` to the labeled preview and used ordinary divs for slot rows. | Recheck: 14 rendered pages, zero HTML errors. Three native date/time browser-support advisories remain in warning mode. |
| 4. Concurrency and privacy checks | Assistant checked the proposal's double-booking and per-owner privacy requirements. | Kept the entire availability-check-and-write inside one locked transaction. Added tests for six simultaneous bookings, foreign-owner actions and receipt access. Explicitly documented that the lock cannot coordinate multiple processes. | Server tests pass. No load/scalability claim is made. |
| 5. Demo preparation | User required a working app and code walkthrough based on the course outline. | Generated setup instructions, a 9:30 walkthrough and question-answer anchors. Did not substitute Swagger or slides for the application. | `DEMO_GUIDE.md`. These are rehearsal aids, not evidence that the student has rehearsed or understands every line. |

## Student review to complete honestly

Before submitting or presenting, run the app on your own computer, follow the demo flow, inspect the named functions, and record what you actually reviewed, changed or tested. Do not sign off on work you have not done. Update this record with actual prompt/output/correction examples if further AI assistance is used. Follow the course's AI disclosure and integrity rules.


## Follow-up: client locations and comments

The user asked to remove all demonstration wording from the site, add private comments to bookings, and support client-selected locations with free travel in Greater Montréal and per-kilometre fees outside it.

The assistant added fixed/client location modes, optional comments, a CMM municipality list, configurable rates and one-way/round-trip pricing. No mapping provider was configured: the application clearly labels road distance as entered by the client and verified by the photographer. A revised total requires client approval. Stored quotes retain their initial rate and base price, and stale approval submissions are rejected.

The assistant removed demonstration/course wording from page copy, renamed the sample action to a portrait template, updated privacy information and added compatibility for old records. Exact old generated description text is cleaned without removing accounts or bookings. Tests were expanded to 60 passing server cases, 19 HTML page states and DOM checks for the new fields/calculations. A real local HTTP flow confirmed a revised travel quote from request through client acceptance. No new visual browser verification is claimed.

One-way distance from the published starting point was used as the stated default while optional preference questions remained unanswered. The photographer can select round-trip pricing. The example $0.75/km is configurable and is not represented as an official rate.
