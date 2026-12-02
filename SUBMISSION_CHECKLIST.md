# Final submission audit

Audit date: December 1, 2026. Project: MiniSession Desk. This assesses the available copy, not any newer unshared files on the student's computer.

## Documents reviewed

- **CourseProject2026.pdf**: final implementation, repository, report, AI-log and defense requirements.
- **SOEN287_Project_Scope.pdf**: one-person-company MVP scope, public repository and live deployment requirement.
- **MiniSession_Desk_Proposal_Groundbreaker.pdf**, updated September 25: the selected product and promised features.
- **SOEN287OutlineFall2026(1).pdf**: course context and project weighting/schedule.
- **Project_Proposal_Stage_Guide.pdf** and **Instructions for submission.docx**: proposal-stage instructions. Their anonymous proposal/pitch formatting does not replace final-report requirements.

The user confirmed that **Course Project: One Person Company** is another name for **CourseProject2026.pdf**. It has been reviewed; no additional PDF is missing.

**Report length conflict resolved:** CourseProject2026 asks for about 4–6 pages; the scope says under 5 pages. The prepared report has exactly **4 pages**, with no extra cover page.

## Requirement-to-evidence matrix

| Requirement | Evidence in this build | Status |
| --- | --- | --- |
| Useful public application | Home, published session pages, guest booking and private receipts | Implemented; live host pending |
| Account registration/login, hashed passwords | Auth routes; Werkzeug scrypt; security tests | Implemented |
| Authenticated CRUD with owner isolation | Event CRUD, empty-slot CRUD, booking edit/cancel; ownership tests | Implemented |
| Meaningful JavaScript DOM feature | Schedule preview, time filter, address/price updates | Implemented; DOM checks passed |
| Validate every submission | POST CSRF, field/schedule validation, signed quote checks | Implemented |
| JSON/file persistence, no SQL | JsonStore, four related arrays, atomic replacement | Implemented |
| Prevent double booking; handle times correctly | Locked same-slot and cross-event/gap checks; UTC storage; DST tests | Implemented |
| Semantic HTML, labeled forms, responsive CSS | 22 rendered pages validated; labels, focus styles and media queries | Implemented; graphical/keyboard rehearsal still needed |
| Safe errors and secret handling | 400/404/409/413/503 responses; env secrets; debug off; bad map-response tests | Implemented |
| Organized readable code | Named route/validation/storage/scheduling/routing modules | Implemented |
| Solo/pair identity in README | Yedidia Tshitenge Ntambue; Groundbreaker; solo | Included; student should confirm spelling/section |
| Real iterative Git history | Original milestone commits plus actual later fixes | Preserved in Git and the archive's history.bundle |
| Public GitHub repository and README | https://github.com/Ytsama26/minisession-desk | Public repository created; verify the published main revision |
| No secrets/runtime data in repository | .gitignore; package excludes instance, environments and backups | Prepared and checked |
| Tag/release named final | Must target the reviewed code freeze | **Pending** |
| Live deployment | Waitress, environment reference, Dockerfile, deployment guide | **Pending; no live URL verified** |
| PDF report with architecture/data/security/AI/limitations/run | submission/Final_Report.pdf, exactly four pages | Repository URL included; deployment status must be updated after completion |
| 3–5 AI examples with judgment | Five examples in AI_LOG.md and condensed report | Included; no invented student review |
| 2–3 supporting slides | Three-slide editable presentation linked below | Prepared |
| 8–10 minute working-app presentation | Nine-minute script, edge case, security measure, code anchors | Prepared; personal rehearsal pending |
| Code defense and small live change | FINAL_PRESENTATION.md practice tasks | Student must complete |
| Moodle final submission | Repo URL/report submission and access checks | **Pending; not submitted** |

## Changes made during this audit

1. Finished the existing automatic-address quote implementation without replacing the project.
2. Prevented overlapping reservations across events owned by the same photographer, including configured gaps and pending mobile requests.
3. Added protected empty-slot add/edit/remove actions and booking contact/comment edits, aligning the proposal with the delivered dashboard.
4. Rejected malformed provider payloads and noncanonical time input; added stored-record/relation checks that fail safely without deleting data.
5. Added a health check, host/cookie deployment settings, private backup command and deployment packaging.
6. Replaced stale manual-distance documentation; prepared the report, five-example AI log and final presentation guide.

## Restore the included history

If the extracted folder has no `.git`, run these commands from its parent directory:

```bash
git clone minisession-desk/history.bundle minisession-desk-with-history
cd minisession-desk-with-history
git remote remove origin
```

The cloned folder contains the same committed source and documentation. Keep any existing runtime `instance` folder private and copy it only if you need those accounts/bookings. The bundle has actual AI-authored commits, not fabricated student activity. If you already have your own repository, reconcile changes there rather than replacing its history.

## Remaining freeze and delivery steps

1. Use the reviewed project copy; if you have a newer unshared local copy, reconcile it before freezing. The One Person Company document identity is confirmed.
2. Review the implementation and record only your actual review/rehearsal in AI_LOG.md. Confirm README name/section.
3. Verify the published `main` revision at https://github.com/Ytsama26/minisession-desk while signed out. The remote URL is configured. Set your own Git identity for future changes; keep the original AI-attributed commits intact.
4. Deploy using persistent JSON storage and HTTPS. Complete the restart/persistence, privacy, concurrency and mapping checks in DEPLOYMENT.md.
5. Update the report/checklist with the verified live URL, without increasing the report beyond four pages. The repository URL is already included. Recheck the report after exporting.
6. When no further code changes remain, commit your final reviewed changes, then run:

```bash
git tag -a final -m "SOEN 287 final submission"
git push origin main
git push origin final
```

Do not overwrite an existing `final` tag without checking which version was submitted. Do not claim this tag exists before running and verifying these commands.

7. Submit the repository URL and PDF report through Moodle by the final deadline in the course materials (December 3, 2026). Confirm the exact Moodle time; the November 12 time in the chat was for Assignment 2, not this submission.
8. Open the live app and three supporting slides for the defense. Rehearse a 9-minute run, leaving the rest for questions.

Presentation: https://chatgpt.com/space/page_c1fbe578b32c8191abed7f5ee78492b0

The deliverable is a reviewed local build with prepared submission materials. It is **not yet evidence of a fully completed final submission** until the pending items above are closed.
