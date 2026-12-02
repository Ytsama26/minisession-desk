"""Build the four-page final report. Optional verified repo/live URLs can be supplied."""
import argparse
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

ROOT = Path(__file__).resolve().parents[1]
pdfmetrics.registerFont(TTFont('ReportSans', str(ROOT/'submission/fonts/LiberationSans-Regular.ttf')))
pdfmetrics.registerFont(TTFont('ReportSans-Bold', str(ROOT/'submission/fonts/LiberationSans-Bold.ttf')))
pdfmetrics.registerFontFamily('ReportSans', normal='ReportSans', bold='ReportSans-Bold', italic='ReportSans', boldItalic='ReportSans-Bold')
parser = argparse.ArgumentParser()
parser.add_argument('--repo-url', default='https://github.com/Ytsama26/minisession-desk')
parser.add_argument('--live-url', default='Not deployed or verified')
args = parser.parse_args()
INK = colors.HexColor('#173e36')
MUTED = colors.HexColor('#596d63')
LINE = colors.HexColor('#dce1d8')
PAPER = colors.HexColor('#f7f5ef')
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='ReportTitle', fontName='ReportSans', fontSize=25, leading=29, textColor=INK, spaceAfter=12))
styles.add(ParagraphStyle(name='ReportH', fontName='ReportSans-Bold', fontSize=12, leading=16, textColor=INK, spaceBefore=10, spaceAfter=6))
styles.add(ParagraphStyle(name='ReportBody', fontName='ReportSans', fontSize=9.6, leading=13.5, textColor=INK, spaceAfter=7))
styles.add(ParagraphStyle(name='ReportSmall', fontName='ReportSans', fontSize=8.5, leading=11.3, textColor=MUTED, spaceAfter=6))
styles.add(ParagraphStyle(name='Cell', fontName='ReportSans', fontSize=8.8, leading=12, textColor=INK))
styles.add(ParagraphStyle(name='CellHead', parent=styles['Cell'], fontName='ReportSans-Bold', textColor=colors.white))
story=[]
def p(text, style='ReportBody'): story.append(Paragraph(text, styles[style]))
def h(text): p(text,'ReportH')
def table(headers, rows, widths):
    content=[[Paragraph(escape(str(x)),styles['CellHead']) for x in headers]]
    content += [[Paragraph(str(x),styles['Cell']) for x in row] for row in rows]
    t=Table(content,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),INK),('VALIGN',(0,0),(-1,-1),'TOP'),
      ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
      ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
      ('LINEBELOW',(0,1),(-1,-1),.5,LINE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PAPER])]))
    story.append(t);story.append(Spacer(1,6))
def page(title):
    if story: story.append(PageBreak())
    p(title,'ReportTitle')

def diagram():
    d=Drawing(512,128)
    def box(x,y,w,top,bottom):
        d.add(Rect(x,y,w,48,strokeColor=INK,fillColor=PAPER,strokeWidth=.8))
        d.add(String(x+w/2,y+29,top,textAnchor='middle',fontName='ReportSans-Bold',fontSize=10,fillColor=INK))
        d.add(String(x+w/2,y+13,bottom,textAnchor='middle',fontName='ReportSans',fontSize=8,fillColor=MUTED))
    box(0,75,144,'Browser','HTML / CSS / JavaScript')
    box(184,75,144,'Flask + Waitress','Sessions / validation / ownership')
    box(368,75,144,'JSON storage','One process / atomic writes')
    box(184,8,144,'Photon + OSRM','Address lookup / road distance')
    for x1,x2 in [(144,184),(328,368)]:
        d.add(Line(x1,99,x2,99,strokeColor=MUTED))
        d.add(Polygon([x2,99,x2-5,102,x2-5,96],fillColor=MUTED,strokeColor=MUTED))
        d.add(Polygon([x1,99,x1+5,102,x1+5,96],fillColor=MUTED,strokeColor=MUTED))
    d.add(Line(256,56,256,75,strokeColor=MUTED))
    d.add(Polygon([256,56,253,61,259,61],fillColor=MUTED,strokeColor=MUTED))
    d.add(Polygon([256,75,253,70,259,70],fillColor=MUTED,strokeColor=MUTED))
    story.append(d)

page('MiniSession Desk')
p('Final project report | SOEN 287 | Fall 2026','ReportSmall')
p('<b>Yedidia Tshitenge Ntambue</b> - Team Groundbreaker - Solo project - Section Q QC<br/>Prepared December 1, 2026. Implementation and documentation produced with disclosed AI assistance.')
h('1. Product, users and scope')
p('MiniSession Desk helps an independent photographer publish a session day and keep reservations in one place. The photographer owns an account and private dashboard. A client visits a public link, chooses a future time, supplies contact details and optional comments, and receives a private booking page without creating an account.')
p('The MVP includes registration/login, event CRUD, generated slots, empty-slot add/edit/remove controls, booking contact edits and cancellation. A published event accepts guest bookings; a draft is private. JavaScript previews the schedule, filters times and updates the selected-time summary. The server enforces all rules independently of those browser controls.')
h('2. Client locations and travel pricing')
p('An event can use a fixed venue or a client-selected address. For mobile sessions, the photographer supplies a complete Greater Montréal starting address, rate and one-way/round-trip policy. The client supplies an address, never kilometres. Photon resolves it and OSRM returns driving distance; the page shows the matched address and calculated price for confirmation.')
p('The free area is the 82 CMM municipalities, classified from the resolved Québec municipality. Outside it, the full road distance from the starting address is billable, rounded to 0.1 km. At $0.75/km, a 120.0 km one-way trip adds $90 to a $75 session. Fees use integer cents with half-up rounding. A failed or ambiguous lookup produces an error rather than a fabricated quote.')
p('Fixed bookings confirm immediately. Mobile requests reserve the time pending the photographer\'s feasibility review. A changed address or total needs client approval; a declined quote releases the slot. Notes and addresses stay off public pages. Payments, contracts, outbound emails, calendar sync and customer accounts remain outside the chosen MVP.')
h('3. Running the application')
p('On Windows, extract the package and double-click <b>START_WINDOWS.cmd</b>, or create a Python virtual environment, install <b>requirements.txt</b> and run <b>python run.py</b>. Open <b>http://127.0.0.1:5000</b>. There are no default credentials. Register a photographer and create a future event. Use an incognito window for the client flow. The local runner has no debugger and uses a temporary session key; stored records survive restart.')
p('Internet is required for dependency installation and live mapping. Public hosting uses <b>python serve.py</b>, a stable environment secret, HTTPS, secure cookies and persistent JSON storage. Detailed commands are in README.md and DEPLOYMENT.md. Do not run multiple processes against the same file.','ReportSmall')

page('Architecture and data')
h('4. Request and storage boundaries')
diagram()
p('Flask routes coordinate authentication, ownership and transactions. Jinja renders escaped HTML; the browser uses vanilla JavaScript. validation.py validates fields and builds UTC slots. scheduling.py checks overlapping reservations and gaps. routing.py calls mapping services outside the JSON transaction lock; travel.py computes the price. External services receive addresses/coordinates, not client names, emails or comments.')
h('5. JSON model')
table(['Collection','Important fields and relationship'],[
('users','id, name, email, password_hash. A user owns many events; only password hashes are stored.'),
('events','id, owner_id, title, date/hours, duration, gap, timezone, status, location_mode, location, price_cents, travel_origin/rate/basis.'),
('slots','id, event_id, starts_at, ends_at. Timestamps are UTC ISO strings; an event contains multiple slots.'),
('bookings','id, event_id, slot_id, name/email, comments, status, location/pricing snapshot and quote_revision. Each slot has at most one booking. Mobile records also preserve distance, municipality, fee and resolved addresses.')],[78,434])
p('Random UUIDs identify records. Relationships are checked before data reaches routes/templates. Money uses integer cents and road distance uses integer tenths of kilometres. Existing booking terms are snapshots, so later event edits do not rewrite agreed prices. The JSON file is outside the static directory and excluded from Git and delivery archives.')
h('6. Availability and time correctness')
p('Every booking transaction reloads current data, checks publication and future time, rejects a reserved slot and rejects an overlapping reservation for the same photographer across any event. The comparison includes the required gap after each appointment. Pending mobile reservations also block time; different photographers remain independent. Exact adjacent gap boundaries are allowed.')
p('An RLock covers the entire check-and-append operation. Saving writes and fsyncs a temporary file, then atomically replaces the old one. A second thread sees the first reservation. The lock protects one process only. Stored-record errors return 503 and never silently reset data. A backup command validates a snapshot and refuses to overwrite an existing backup.')
p('Input and display use America/Toronto; storage uses UTC. Dates/times must use the expected calendar/minute format. Nonexistent or ambiguous daylight-saving times are rejected. Booked slots cannot be moved or removed without first cancelling the reservation.','ReportSmall')

page('Security and verification')
h('7. Security self-review')
table(['Threat / boundary','Implemented control and practical limit'],[
('IDOR (named attack)','Replacing an event, slot or booking ID in a URL does not grant access. owned_event/owned_slot verify owner_id against the signed-in user on every private action; foreign access returns 404. Tests cover read and mutation routes.'),
('Passwords and sessions','Werkzeug scrypt hashes, signed session cookies, session replacement on login, HttpOnly and SameSite=Lax. HTTPS hosting requires COOKIE_SECURE=1 and a permanent secret from the environment. No reset or email-verification flow yet.'),
('CSRF and XSS','Every POST checks a session CSRF token using constant-time byte comparison. Jinja autoescapes strings; browser updates use textContent. CSP forbids inline scripts. User HTML is not marked safe.'),
('Forged travel prices','A signed, 15-minute quote is bound to the browser session, exact address, pricing policy and event/booking. The server verifies it and recalculates cents; client-entered distances/totals are ignored. Quote revisions reject stale approvals.'),
('Privacy and failure','Private receipts need both an unguessable ID and the creating browser session. Errors handle bad input, storage and provider failures. Public pages omit client data. Host allowlisting is configurable; rejected hosts have a safe error response.')],[112,400])
h('8. Observed checks on December 1, 2026')
table(['Check','Result'],[
('Server regressions','114 passed: auth, ownership, input/DST handling, persistence, concurrent bookings, signed quotes, record guards, backup safety and host/cookie settings.'),
('Rendered HTML / DOM','22 rendered page states: zero HTML errors. 45 JSDOM assertions passed against four rendered states, including stale map responses and quote invalidation.'),
('Live HTTP / map integration','Waitress flow passed registration, publish, booking, duplicate conflict and privacy checks. Live public-address routing returned 138.5 km Montréal to Trois-Rivières: $103.88 travel at $0.75/km, $178.88 with a $75 session.')],[112,400])
p('These checks used fictional data. They do not establish visual/mobile layout quality, keyboard/screen-reader usability, Windows execution, Docker build success, load capacity or public deployment. A graphical browser rehearsal and deployed-server restart test still need completion. See VERIFICATION.md for scope and repeatable commands.','ReportSmall')

page('AI use and final status')
h('9. Five representative AI examples')
table(['Prompt / task context','Output, correction and judgment'],[
('Working milestone','User said no code had been written and asked for implementation. The assistant generated the Flask/JSON app and walkthrough. Kept the proposal\'s small stack and an executable booking flow.'),
('Malformed CSRF input','Assistant testing exposed a non-ASCII token TypeError. The assistant changed the constant-time comparison to bytes and retained a regression test for handled HTTP 400.'),
('Comments and mobile venues','User requested private extra information, flexible venues and removal of demo copy. The assistant added private notes, booking snapshots and owner review; the first distance entry was manual.'),
('Automatic kilometres','User rejected manual distance input. The assistant replaced it with Photon/OSRM lookup and signed quotes, address confirmation and stale-response protection. Failed lookup never becomes free travel.'),
('Final requirements audit','Assistant found missing slot controls and cross-event conflicts, added ownership/race checks and prepared final materials. A new host-header test exposed a navigation error on rejected hosts; the error response was corrected.')],[112,400])
p('These are actual task/review summaries, not invented verbatim transcripts or claims of student coding. The implementation, tests and report were produced with AI assistance. The student still needs to run, review and explain the code and record only review work actually performed. AI_LOG.md provides detail; no pair-contribution split applies to this solo project.')
h('10. Limits, future work and submission status')
p('Remaining product limits include one-process storage, map availability/accuracy, owner review of travel feasibility, session-bound receipts and pending holds without automatic expiry. Future improvements include rate limiting, account recovery, retention controls, operational backups and more complete accessibility/device testing. No customer interviews, paying users or commercial validation are claimed.')
table(['Final delivery item','Current status'],[
('Repository URL',escape(args.repo_url)),
('Live application URL',escape(args.live_url)),
('Code-freeze tag','The final tag is pending the reviewed freeze and verified remote push.'),
('Presentation / submission','Three supporting slides and a nine-minute guide are prepared. Personal rehearsal and Moodle delivery remain pending.')],[112,400])
p('Requirements reviewed: CourseProject2026.pdf; SOEN287_Project_Scope.pdf; the updated MiniSession Desk proposal and course outline. Proposal-stage submission instructions were distinguished from final requirements. The user confirmed that Course Project: One Person Company is CourseProject2026.pdf; no additional document is missing. Four pages satisfy both the 4–6-page guidance and the scope\'s under-five-page limit.','ReportSmall')
p('Technical references: CMM territory list (cmm.qc.ca/a-propos/territoires-et-municipalites/); Photon (github.com/komoot/photon); OSRM HTTP API; Render web-services/disks/free documentation; Flask Waitress documentation. Full links and operating steps appear in the repository.','ReportSmall')

out=ROOT/'submission'/'Final_Report.pdf';out.parent.mkdir(exist_ok=True)
def decorate(canvas, doc):
    canvas.setTitle('MiniSession Desk - SOEN 287 Final Project Report')
    canvas.setAuthor('Yedidia Tshitenge Ntambue; AI assistance disclosed')
    canvas.setStrokeColor(LINE); canvas.line(42,755,570,755);canvas.line(42,38,570,38)
    canvas.setFont('ReportSans',8);canvas.setFillColor(MUTED)
    canvas.drawString(42,767,'SOEN 287  /  MINISESSION DESK')
    canvas.drawString(42,25,'Groundbreaker - Final project report - December 1, 2026')
    canvas.drawRightString(570,25,f'{doc.page} / 4')
doc=SimpleDocTemplate(str(out),pagesize=(612,792),rightMargin=50,leftMargin=50,topMargin=51,bottomMargin=51)
doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
if doc.page != 4:
    raise RuntimeError(f'Report must be four pages, found {doc.page}. Revise content before delivery.')
print(out)
