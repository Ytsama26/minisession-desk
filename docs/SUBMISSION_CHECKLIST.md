# Final submission checklist

MiniSession Desk — Yedidia Tshitenge Ntambue — Groundbreaker — solo — Section Q QC.

## What to submit

1. **Repository URL:** https://github.com/Ytsama26/minisession-desk
2. **Graded version:** the `final` tag, https://github.com/Ytsama26/minisession-desk/tree/final
3. **Four-page PDF:** [Final_Report.pdf](../submission/Final_Report.pdf). It includes the product, architecture diagram, JSON model, security review, four AI examples, limits and run instructions.
4. **AI log:** [AI_LOG.md](../AI_LOG.md), already in the repository and summarized in the report. Upload it separately only if the Moodle activity requests it.
5. **Presentation:** [three-slide deck](https://chatgpt.com/space/page_c1fbe578b32c8191abed7f5ee78492b0). Export a PPTX through its UI for an offline copy. The [presentation guide](FINAL_PRESENTATION.md) has both a five-minute plan matching the stated demo slot and the outline's longer alternative.
6. **Optional deployed application:** https://yedidiat.pythonanywhere.com/

The source ZIP is a local-running backup. GitHub remains the code submission because the course also evaluates commit history. Do not upload private booking data, credentials, virtual environments, dependency folders or backup files.

## Requirements checked

| Requirement | Evidence |
| --- | --- |
| Public application and booking workflow | Published session pages, booking form and private receipt |
| Registration/login and protected CRUD | Password hashing, session checks, event/slot/booking management |
| Per-user isolation | Owner checks on private actions; foreign records return 404 |
| Dynamic JavaScript | Schedule preview, time filters, address and price updates |
| Server-side input validation | Fields, schedules, CSRF, map responses and signed quote validation |
| File/JSON persistence without SQL | Four related record arrays; atomic save and integrity guards |
| Double-booking and date/time correctness | One-process locked transactions, cross-event gaps, UTC/DST tests |
| Semantic HTML and responsive CSS | 29 rendered states validated; labels, focus styles and media queries |
| Tests and error handling | 201 server tests and 52 DOM assertions; handled invalid-input/provider/storage errors |
| Secrets and production configuration | Private stable keys, encrypted sender credentials, ignored runtime files, debug off |
| README and meaningful Git history | Team/stack/features/setup documented; existing history retained |
| Final PDF and AI log | Four pages; four actual correction examples with prompts, outputs and reasons |
| Slides and code defense | Three slides plus live workflow, conflict, IDOR and code-change practice |
| Deployment | Free host already verified; optional under the TA's November 26 clarification |

CourseProject2026.pdf requires approximately 4–6 report pages; SOEN287_Project_Scope.pdf says under 5. Exactly **four pages** satisfies both. The proposal's core booking and owner-management scope is present. Outbound email and Google login are later extensions, not requirements that replace the core booking flow.

## Version and configuration

The user confirmed that the earlier version had **not** been submitted on Moodle and requested updating `final`. Keep the original snapshot available as `final-original-2026-12-03`; the revised `final` should identify the updated source and report. Verify both remote refs before submitting. Do not rewrite development history.

- Gmail sending is implemented and one actual inbox delivery was verified. At the latest hosted check the sender was disconnected. Use **Dashboard → Connect your email**, complete private Gmail verification, then check a test email before demonstrating sending.
- Google account sign-in has tested code, but the hosted Google client ID is missing. Its button stays hidden. [Google setup](GOOGLE_SIGNIN.md) and a real sign-in/consent check are needed only to activate that extension.
- Microsoft mail and unsupported provider choices are hidden while unconfigured.
- The core password login, dashboard and booking workflow can be submitted and demonstrated without those optional provider connections.

## Actions only the student can complete

1. Read the report and AI log; confirm the name/section and that the first-person statements accurately describe your requests and actions.
2. Open Moodle's **Course Project Final Submission** activity. The outline gives **December 3, 2026**; confirm the exact closing time and whether the activity is accepting submissions. No extension or submission receipt has been verified here.
3. Paste the repository URL, upload the four-page PDF, and add any separate files explicitly requested by that activity. If a submission button follows “Save changes,” complete it. Verify the status and keep the receipt. **Nothing has been submitted to Moodle by this assistant.**
4. Rehearse on the presentation computer: launch, register/sign in, publish a future event, book from another session, demonstrate a duplicate conflict and owner isolation. Check narrow layout, keyboard focus and persistence after restart. Automated tests do not establish your personal code understanding.
5. Be ready to explain and change the code yourself. Start with `public_event`, `owner_conflict`, `JsonStore.transaction`, ownership checks and signed travel quotes.
6. Keep free hosting available if needed for grading. The last observed expiry was January 3, 2027; use **Run until 1 month from today** in PythonAnywhere before expiry. No paid upgrade is needed.

## Sources reviewed

CourseProject2026.pdf (Sections 2, 4, 6–7); SOEN287_Project_Scope.pdf; MiniSession_Desk_Proposal_Groundbreaker.pdf; the supplied TA announcement, **Final Demo – Additional Information**, November 26, 2026. The announcement makes deployment optional for bonus points. Assignment 1–3 exercise packages and proposal/pitch submission instructions are separate deliverables, not extra final-project uploads.
