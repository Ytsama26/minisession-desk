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
p('<b>Yedidia Tshitenge Ntambue</b> - Team Groundbreaker - Solo project - Section Q QC')
h('1. Product, users and scope')
p('My project helps independent photographers publish session days and manage reservations. Clients choose a time, leave private instructions and book at a fixed venue or request their own location. The photographer has a private dashboard; clients receive a private receipt without creating an account.')
p('The application includes registration/login, event CRUD, generated slots, empty-slot add/edit/remove controls, booking contact edits and cancellation. Only published events accept public bookings. JavaScript previews schedules, filters times and updates address/price summaries. The server checks all rules independently of the browser.')
h('2. Locations, pricing and confirmation')
p('I requested flexible venues for photographers who attend client events. Clients enter a complete address, never kilometres. Photon resolves the address and OSRM calculates road distance from the photographer\'s Greater Montréal starting address. The client confirms the matched address; failed or ambiguous lookups produce an error instead of a guessed fee.')
p('The free area is the 82 CMM municipalities, identified from the resolved Québec municipality. Outside it, the full road distance from the starting address is billable, rounded to 0.1 km. At $0.75/km, a 120.0 km one-way trip adds $90 to a $75 session. Rates and one-way/round-trip policy are configurable; prices use integer cents and half-up rounding.')
p('Fixed bookings confirm immediately. Mobile requests hold the time pending photographer review. Changed address or price terms require client approval; declining releases the slot. When the photographer has connected a sender, booking and review emails use that address. The booking is saved before sending, so an email failure does not lose the reservation. Payments and calendar sync are outside the MVP.')
h('3. Running the application')
p('Extract the source ZIP and double-click <b>START_WINDOWS.cmd</b>, or create a Python virtual environment, install <b>requirements.txt</b> and run <b>python run.py</b>. Open <b>http://127.0.0.1:5000</b>. Register a photographer, create a future event and use a separate browser session for the client. There are no default credentials. The local runner has debug off and saves a private session key under the ignored instance directory.')
p('The free hosted version is <b>'+escape(args.live_url)+'</b>. It uses HTTPS, one WSGI worker and persistent JSON outside the checkout. Local and hosted records are separate. Gmail sending requires each photographer\'s app password and mailbox verification through <b>Connect your email</b>. Google account sign-in is implemented and tested locally but remains hidden on the host until a Google client ID is configured. Email/password login works independently.','ReportSmall')

page('Architecture and data')
h('4. Request and storage boundaries')
diagram()
p('Flask handles routes, sessions, validation, ownership and transactions. Jinja renders escaped HTML; vanilla JavaScript updates the interface. validation.py builds UTC slots, scheduling.py checks conflicts, routing.py calls map providers outside the JSON lock, and travel.py calculates prices. Only addresses and coordinates go to map providers.')
p('After a booking transaction, notifications.py requests delivery through email_connections.py. TLS protects SMTP transport; email_vault.py encrypts sender settings separately from booking JSON. Optional Google login verifies identity tokens on the server and does not grant permission to send Gmail.')
h('5. JSON model')
table(['Collection','Fields and relationships'],[
('users','id, name, email, password_hash; optional unique google_subject. Only Google-only users can have a null password hash. A user owns events.'),
('events','id, owner_id, title, date/hours, duration, gap, timezone, status, location_mode, location, price_cents and travel policy.'),
('slots','id, event_id, starts_at, ends_at. UTC timestamps; multiple slots belong to an event.'),
('bookings','id, event_id, slot_id, name/email, comments, status, quote_revision, location/pricing snapshot and email delivery status. One booking per slot.')],[78,434])
p('UUIDs identify records; money is cents and distance is tenths of kilometres. Integrity checks validate records and relationships before use. Booking snapshots preserve agreed terms after event edits. Private sender passwords and token caches are encrypted in a separate file, never in booking data, cookies or the repository.')
h('6. Availability and time correctness')
p('Within one locked transaction, the server reloads data, checks publication and future time, rejects a reserved slot and checks other bookings for the same photographer across all events. Gaps and pending mobile holds count as occupied time; different photographers remain independent. Exact adjacent gap boundaries are allowed.')
p('An RLock covers the check-and-write operation. Saving fsyncs a temporary file and replaces the old file atomically. This protects one process only. Invalid storage returns a handled 503 instead of silently resetting records. Backups validate the snapshot and refuse to overwrite an existing backup.')
p('Input and display use America/Toronto; storage uses UTC. Invalid, ambiguous and nonexistent daylight-saving times are rejected. Booked slots cannot be moved or removed until the reservation is cancelled.','ReportSmall')

page('Security and verification')
h('7. Security self-review')
p('Untrusted inputs include form fields, URL identifiers, map responses and optional Google identity tokens. The server validates them before use and checks ownership for every private operation.')
table(['Threat / boundary','Control and practical limit'],[
('IDOR: named attack','Changing an event, slot or booking ID does not grant access. Server lookups compare owner_id with the signed-in user; foreign access returns 404. Tests cover private reads and mutations.'),
('Accounts and sessions','Password accounts use Werkzeug scrypt. Signed cookies are HttpOnly and SameSite=Lax; HTTPS uses Secure cookies. Login replaces the session. Google tokens require signature, audience, issuer, expiry and one-use nonce checks; existing users confirm their local password before linking.'),
('CSRF and XSS','State-changing forms require a session CSRF token. Jinja escapes user text; DOM updates use textContent. CSP blocks inline scripts. Configured Google login permits only its required provider origins. Microsoft OAuth has separate state and browser-binding checks.'),
('Forged prices','Signed quotes expire after 15 minutes and bind the exact address, policy, event/reservation and browser. The server recalculates cents and rejects modified, expired or stale approvals.'),
('Mail and privacy','Private receipts require the creating browser session. Sender authorization is separate from website registration. Credentials are encrypted outside source/data; SMTP requires TLS. Connection codes expire and have attempt limits. Failed sends preserve bookings.')],[112,400])
h('8. Verification and its limits')
table(['Check','Observed result'],[
('Server regressions','201 tests passed: booking races, owner isolation, validation/DST, JSON integrity, travel quotes, email connection/delivery behavior and Google token/account-linking checks. Provider calls are replaced in automated tests.'),
('HTML and JavaScript','29 rendered states: zero reported HTML errors. 52 DOM assertions passed against five rendered states, including stale address responses and the Google credential POST form.'),
('Hosted checks','Earlier HTTPS, booking/privacy, mapping and restart checks passed. A real Gmail confirmation reached the test client inbox. The latest deployment preserved booking data and private configuration; Google client registration is still pending.')],[112,400])
p('Verification is AI-assisted and described in docs/VERIFICATION.md. Automated tests do not prove live OAuth consent, future email delivery, accessibility or production load. The sender was disconnected at the latest hosted check; reconnect and test before demonstrating email. Windows, full phone-width/keyboard and screen-reader rehearsal remain separate checks.','ReportSmall')

page('AI collaboration and next steps')
h('9. Four representative AI examples')
p('I used ChatGPT/Codex during implementation, debugging, testing and documentation. These shortened prompts focus on corrections I requested, not every interaction. I provided the feedback; the code revisions were AI-assisted. AI_LOG.md records the same examples in more detail.')
table(['My prompt','AI output, requested correction and reason'],[
('Add comments and flexible venues','AI added private comments, client addresses and travel-price controls. The earlier fixed-venue form missed instructions and did not fit client events, so I requested those changes.'),
('Calculate distance from the address','The first travel version asked clients for kilometres. I rejected that field: clients should not measure the trip or determine the charge. AI-assisted revisions use Photon/OSRM and server-verified quotes; failed lookups do not invent a fee.'),
('Email the client from the photographer','AI added sending and setup instructions. A receipt page alone was incomplete and a fictional sender could not send. I specified real test accounts and completed private authorization. Bookings now survive send failures; an assisted inbox check verified one delivery.'),
('Google login; remove inactive options','AI added conditional provider controls and Google identity verification. I clarified that account login differs from Gmail sending and asked to remove nonworking choices. Google stays hidden without a client ID; linking an existing account requires its password.')],[112,400])
h('10. Limitations and future work')
p('The MVP uses one server process and depends on map-provider availability and accuracy. The photographer checks travel feasibility; pending requests have no automatic expiry. Receipts depend on the client browser session. There is no payment flow, password reset, general request throttling, automatic retry queue or cancellation email.')
p('For a future version, I would prioritize account recovery, broader device/accessibility testing, retention controls and an email retry queue. Google sign-in needs operator registration and a real consent-flow test. Microsoft mail is inactive on the host, and unsupported provider options are hidden. These optional integrations are not required to demonstrate the working password-login and booking workflow.')
table(['Delivery item','Location / action'],[
('Source and reviewed version',escape(args.repo_url)+'<br/>Use the final tag for the code-freeze snapshot.'),
('Application and slides',escape(args.live_url)+'<br/>Three-slide deck and both 5-minute and 9-minute plans are linked in docs/FINAL_PRESENTATION.md.'),
('Student submission','Upload this PDF and the repository URL in the Moodle final-project activity. Confirm the deadline there, verify the submitted files and retain the submission receipt. Rehearse the code defense yourself.')],[112,400])
p('Course sources: CourseProject2026.pdf (Sections 2, 4, 6-7), SOEN287_Project_Scope.pdf, MiniSession_Desk_Proposal_Groundbreaker.pdf, and the TA\'s November 26 deployment announcement. Four pages satisfy both report-length instructions.','ReportSmall')
p('Technical references: README.md and the deployment, email and Google setup guides link the official mapping, Flask, hosting and identity-provider documentation.','ReportSmall')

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
