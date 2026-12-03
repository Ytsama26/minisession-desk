# Final submission checklist

Project: MiniSession Desk. The implementation was checked against the course requirements on December 1, 2026; publication and documentation status are updated below.

## Documents reviewed

- **CourseProject2026.pdf**: final implementation, repository, report, AI-log and defense requirements.
- **SOEN287_Project_Scope.pdf**: one-person-company MVP scope and public repository. Its original mandatory-deployment wording is updated by the later TA announcement below.
- **Final Demo – Additional Information**, Saebyeok Chu, November 26, 2026: deployment is optional and eligible for bonus points; questions will assess understanding of the project's code. This later guidance governs the deployment status in this checklist.
- **MiniSession_Desk_Proposal_Groundbreaker.pdf**, updated September 25: the selected product and promised features.
- **SOEN287OutlineFall2026(1).pdf**: course context and project weighting/schedule.
- **Project_Proposal_Stage_Guide.pdf** and **Instructions for submission.docx**: proposal-stage instructions. Their anonymous proposal/pitch formatting does not replace final-report requirements.

**Report length conflict resolved:** CourseProject2026 asks for about 4–6 pages; the scope says under 5 pages. The prepared report has exactly **4 pages**, with no extra cover page.

## Requirement-to-evidence matrix

| Requirement | Evidence in this build | Status |
| --- | --- | --- |
| Useful public-facing application | Home, published session pages, guest booking and private receipts | Implemented; local and hosted flows verified |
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
| Real iterative Git history | Original milestone commits plus actual later fixes | Preserved in the repository |
| Public GitHub repository and README | https://github.com/Ytsama26/minisession-desk | Published; public read access verified |
| No secrets/runtime data in repository | .gitignore; package excludes instance, environments and backups | Prepared and checked |
| Tag/release named final | The tag must identify the reviewed submission commit | **Pending GitHub sign-in and publication** |
| Online deployment bonus (optional) | https://yedidiat.pythonanywhere.com/ | Free hosting verified December 3; local fallback retained |
| PDF report with architecture/data/security/AI/limitations/run | submission/Final_Report.pdf, exactly four pages | Repository/live URLs and verification results included |
| 3–5 AI examples with judgment | Four examples in [AI_LOG.md](../AI_LOG.md) and the report | Included; implementation and user feedback distinguished |
| 2–3 supporting slides | Three-slide editable presentation linked below | Prepared |
| 8–10 minute working-app presentation | Nine-minute script, edge case, security measure, code anchors | Prepared; personal rehearsal pending |
| Code defense and small live change | [Presentation guide](FINAL_PRESENTATION.md) practice tasks | Personal rehearsal pending |
| Moodle final submission | Repo URL/report submission and access checks | **Pending; not submitted** |

## Changes made during this audit

1. Finished the existing automatic-address quote implementation without replacing the project.
2. Prevented overlapping reservations across events owned by the same photographer, including configured gaps and pending mobile requests.
3. Added protected empty-slot add/edit/remove actions and booking contact/comment edits, aligning the proposal with the delivered dashboard.
4. Rejected malformed provider payloads and noncanonical time input; added stored-record/relation checks that fail safely without deleting data.
5. Added a health check, host/cookie deployment settings, private backup command and deployment packaging.
6. Replaced stale manual-distance documentation; prepared the report, AI collaboration log and final presentation guide.

## Final delivery and rehearsal

1. Use the latest project copy; reconcile any newer local work before freezing.
2. Review the implementation, rehearse the walkthrough, and record the completed review in [AI_LOG.md](../AI_LOG.md). Confirm the README name and section.
3. Keep the published repository up to date and preserve its development history. Set your own Git identity for future changes.
4. Verify the local booking flow, private dashboard, mobile-width layout and keyboard navigation on the presentation computer. Optional: use the free hosting setup and complete the checks in [DEPLOYMENT.md](DEPLOYMENT.md). No paid hosting is authorized or required.
5. The verified live URL is in the report/checklist. Keep the report at four pages and recheck it after any later edit. Renew the free web app before January 3, 2027 if it is still needed.
6. Publish the `final` tag at the reviewed commit once GitHub sign-in is complete. The temporary automation was not installed. After publication, inspect the tag:

```bash
git fetch origin --tags
git show final --stat
```

Verify that the remote tag targets the reviewed commit. Once published, preserve it; check which version was submitted before changing the frozen submission.

7. Submit the repository URL and PDF report through Moodle by December 3, 2026. Confirm the exact closing time on Moodle.
8. Open the running local application (or a verified hosted copy) and three supporting slides for the defense. Rehearse a 9-minute run, leaving the rest for questions.

Presentation: https://chatgpt.com/space/page_c1fbe578b32c8191abed7f5ee78492b0

The repository, report and optional free deployment are prepared. Publishing the `final` tag remains pending. Personal rehearsal, the defense and Moodle submission also remain.
