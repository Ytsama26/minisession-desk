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
parser.add_argument('--live-url', default='https://yedidiat.pythonanywhere.com/')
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
    box(184,75,144,'Flask / WSGI','Sessions / validation / ownership')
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
p('<b>Yedidia Tshitenge Ntambue</b> - Team Groundbreaker - Solo project - Section Q QC<br/>Fall 2026 | AI collaboration is described in Section 9.')
h('1. Product, users and scope')
p('My project, MiniSession Desk, helps an independent photographer publish a session day and manage reservations. I wanted clients to choose a time, leave instructions and request a location. The photographer uses a private dashboard; clients book through a public link and receive a private booking page without creating an account.')
p('The MVP includes registration/login, event CRUD, generated slots, empty-slot add/edit/remove controls, booking contact edits and cancellation. A published event accepts guest bookings; a draft is private. JavaScript previews the schedule, filters times and updates the selected-time summary. The server enforces all rules independently of those browser controls.')
h('2. Client locations and travel pricing')
p('I requested flexible locations because a photographer may travel to a client\'s event. A session can use a fixed venue or a client-selected address. For mobile sessions, the photographer supplies a Greater Montréal starting address, rate and one-way/round-trip policy. Clients enter an address, never kilometres. Photon resolves it and OSRM supplies road distance; the form shows the matched address and price for confirmation.')
p('The free area is the 82 CMM municipalities, classified from the resolved Québec municipality. Outside it, the full road distance from the starting address is billable, rounded to 0.1 km. At $0.75/km, a 120.0 km one-way trip adds $90 to a $75 session. Fees use integer cents with half-up rounding. A failed or ambiguous lookup produces an error rather than a fabricated quote.')
p('Fixed bookings confirm immediately. Mobile requests reserve the time pending the photographer\'s feasibility review. A changed address or total needs client approval; a declined quote releases the slot. Notes and addresses stay off public pages. Payments, contracts, outbound emails, calendar sync and customer accounts remain outside the chosen MVP.')
h('3. Running the application')
p('On Windows, extract the package and double-click <b>START_WINDOWS.cmd</b>, or create a Python virtual environment, install <b>requirements.txt</b> and run <b>python run.py</b>. Open <b>http://127.0.0.1:5000</b>. There are no default credentials. Register a photographer and create a future event. Use an incognito window for the client flow. The local runner has no debugger and uses a temporary session key; stored records survive restart.')
p('The optional online version runs free on PythonAnywhere at <b>'+escape(args.live_url)+'</b>. Hosting uses one WSGI worker, HTTPS, a stable private secret and persistent JSON outside the checkout. Register separately on the hosted version; local records are not uploaded. Internet is required for live mapping. The local version remains the presentation fallback. Setup and free-account renewal are in docs/DEPLOYMENT.md.','ReportSmall')

page('Architecture and data')
h('4. Request and storage boundaries')
diagram()
p('My application uses Flask routes for authentication, ownership and transactions. Jinja renders escaped HTML; the browser uses vanilla JavaScript. validation.py validates fields and builds UTC slots. scheduling.py checks overlaps and gaps. routing.py calls mapping services outside the JSON transaction lock; travel.py computes the price. Only addresses and coordinates are sent to mapping services.')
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
p('The main untrusted inputs in my project are account and booking forms, object IDs in URLs, and map-provider responses. Server validation checks these inputs before use; authorization checks determine which records a user may access.')
table(['Threat / boundary','Implemented control and practical limit'],[
('IDOR (named attack)','Replacing an event, slot or booking ID in a URL does not grant access. owned_event/owned_slot verify owner_id against the signed-in user on every private action; foreign access returns 404. Tests cover read and mutation routes.'),
('Passwords and sessions','Werkzeug scrypt hashes, signed session cookies, session replacement on login, HttpOnly and SameSite=Lax. HTTPS hosting requires COOKIE_SECURE=1 and a permanent secret from the environment. No reset or email-verification flow yet.'),
('CSRF and XSS','Every POST checks a session CSRF token using constant-time byte comparison. Jinja autoescapes strings; browser updates use textContent. CSP forbids inline scripts. User HTML is not marked safe.'),
('Forged travel prices','A signed, 15-minute quote is bound to the browser session, exact address, pricing policy and event/booking. The server verifies it and recalculates cents; client-entered distances/totals are ignored. Quote revisions reject stale approvals.'),
('Privacy and failure','Private receipts need both an unguessable ID and the creating browser session. Errors handle bad input, storage and provider failures. Public pages omit client data. Host allowlisting is configurable; rejected hosts have a safe error response.')],[112,400])
h('8. AI-assisted verification: December 1–3, 2026')
table(['Check','Result'],[
('Server regressions','114 passed: auth, ownership, input/DST handling, persistence, concurrent bookings, signed quotes, record guards, backup safety and host/cookie settings.'),
('Rendered HTML / DOM','22 rendered page states: zero HTML errors. 45 JSDOM assertions passed against four rendered states, including stale map responses and quote invalidation.'),
('Hosted HTTP / mapping','PythonAnywhere passed HTTPS, registration, fixed/mobile booking, duplicate/privacy checks and persistence after worker reload. Montréal travel was free; a 138.5 km Trois-Rivières trip added $103.88 to a $75 session ($178.88 total). Desktop Chrome address updates and time filtering also worked.')],[112,400])
p('These checks used fictional data. Full mobile/accessibility review and Windows rehearsal remain pending; Docker was not used. The tests cover one process, not production load. See docs/VERIFICATION.md for the dated local/hosted results and repeatable commands.','ReportSmall')

page('AI collaboration and next steps')
h('9. Four representative AI examples')
p('I used ChatGPT/Codex to generate the initial Flask/JSON application and assist with later implementation, testing and documentation. My role included defining requirements and requesting workflow corrections. These examples paraphrase my requests; AI_LOG.md contains the fuller record.')
table(['My request','AI output, my feedback and the result'],[
('Working application','I asked for an executable booking app for the milestone. AI generated the Flask routes, owner dashboard, public booking flow, JSON storage and run instructions. I then requested the improvements below for photographers working at client events.'),
('Clearer site wording','I asked to remove demo references from product pages and the sample event. AI revised the site copy and privacy wording. I wanted the site to read like a usable booking service while retaining its explanation of data handling.'),
('Comments and flexible venues','I requested optional client instructions, client-chosen addresses and travel pricing. AI added private comments and location/pricing controls. A fixed venue did not cover client events; the first travel version still required manual kilometres.'),
('Automatic distance','I rejected the manual kilometre field and asked for address-based distance and price updates. AI added Photon/OSRM routing and signed quotes. Clients now confirm the resolved address; failed lookups show an error instead of a guessed price.')],[112,400])
h('10. Limits, future work and submission status')
p('My current MVP is limited to one server process and depends on map-provider availability and accuracy. The photographer still checks travel feasibility; receipts depend on the client\'s browser session, and pending requests do not expire automatically. For a future version, I would prioritize account recovery, rate limiting, retention controls and broader accessibility/device testing.')
table(['Final delivery item','Current status'],[
('Repository URL',escape(args.repo_url)),
('Optional online version',escape(args.live_url)),
('Code-freeze tag','Before submission, publish and verify the final tag at the reviewed commit. Online hosting is optional.'),
('Presentation / submission','Three slides and a nine-minute guide are prepared. I still need to rehearse, complete the defense and submit through Moodle.')],[112,400])
p('Course references: CourseProject2026.pdf; SOEN287_Project_Scope.pdf; the proposal and course outline. The TA announcement Final Demo - Additional Information (November 26, 2026) clarifies that deployment is optional for bonus points. Four pages meet both report-length instructions.','ReportSmall')
p('Technical references: CMM territory list (cmm.qc.ca/a-propos/territoires-et-municipalites/); Photon (github.com/komoot/photon); OSRM HTTP API; PythonAnywhere free-account, Flask, HTTPS and allowlist documentation; Flask Waitress documentation. Full links and operating steps appear in the repository.','ReportSmall')

out=ROOT/'submission'/'Final_Report.pdf';out.parent.mkdir(exist_ok=True)
def decorate(canvas, doc):
    canvas.setTitle('MiniSession Desk - SOEN 287 Final Project Report')
    canvas.setAuthor('Yedidia Tshitenge Ntambue; AI assistance disclosed')
    canvas.setStrokeColor(LINE); canvas.line(42,755,570,755);canvas.line(42,38,570,38)
    canvas.setFont('ReportSans',8);canvas.setFillColor(MUTED)
    canvas.drawString(42,767,'SOEN 287  /  MINISESSION DESK')
    canvas.drawString(42,25,'Groundbreaker - Final project report - Fall 2026')
    canvas.drawRightString(570,25,f'{doc.page} / 4')
doc=SimpleDocTemplate(str(out),pagesize=(612,792),rightMargin=50,leftMargin=50,topMargin=51,bottomMargin=51)
doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
if doc.page != 4:
    raise RuntimeError(f'Report must be four pages, found {doc.page}. Revise content before delivery.')
print(out)
