# Optional free deployment

The TA announcement **Final Demo – Additional Information**, dated **November 26, 2026**, says online deployment is optional and eligible for bonus points. This updates the older scope PDF. The application can be demonstrated locally using `START_WINDOWS.cmd` or `python run.py`.

**Live application: https://yedidiat.pythonanywhere.com/**. The hosting budget is **$0**, using PythonAnywhere's Beginner account. HTTPS, account registration, fixed/mobile bookings, duplicate conflicts, privacy, automatic mapping and persistence after a web-worker reload were verified on **December 3, 2026**. See [VERIFICATION.md](VERIFICATION.md) for the actual checks and limits. Keep the local copy ready for the presentation.

The current Web tab expiry is **January 3, 2027**. Before that date, sign in and click **Run until 1 month from today**; repeat monthly while the site is needed for grading. This renewal does not require an upgrade. Hosted accounts and bookings are separate from any local JSON data.

## PythonAnywhere Beginner account

Official information checked December 3, 2026: the free account provides one Python web application, one worker, 512 MiB of persistent file storage, HTTPS on the assigned PythonAnywhere domain, and restricted outbound access. The web application has a one-month expiry; renew it from the dashboard when required to keep it available for grading.

The free outbound allowlist includes `photon.komoot.io` and `router.project-osrm.org`. The app's default `routing.openstreetmap.de` host is not listed, so the hosted app uses the compatible OSRM endpoint below through an environment setting. Live hosted lookup returned a free Montréal quote and a 138.5 km route to Trois-Rivières. Future deployments should repeat these checks because external mapping services can fail.

1. Create a **Beginner / $0** account at https://www.pythonanywhere.com/pricing/ .
2. Open a Bash console. Clone this repository, then create a virtual environment using a Python version also available in the Web tab (Python 3.12 is the locally tested version):

```bash
git clone https://github.com/Ytsama26/minisession-desk.git
cd minisession-desk
python3.12 -m venv ~/.virtualenvs/minisession-desk
~/.virtualenvs/minisession-desk/bin/python -m pip install -r requirements.txt
```

3. Create private settings outside the repository. Replace `YOUR_USERNAME.pythonanywhere.com` with the exact assigned hostname. Run this Python code in the account's console. It preserves an existing settings file and never prints the secret:

```python
import json
import os
import secrets
from pathlib import Path

site_hostname = "YOUR_USERNAME.pythonanywhere.com"
settings_dir = Path.home() / ".config" / "minisession-desk"
settings_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
settings_path = settings_dir / "environment.json"
settings = {
    "SECRET_KEY": secrets.token_hex(32),
    "DATA_PATH": str(Path.home() / "minisession-data" / "data.json"),
    "COOKIE_SECURE": "1",
    "TRUSTED_HOSTS": site_hostname,
    "PHOTON_URL": "https://photon.komoot.io/api/",
    "OSRM_URL": "https://router.project-osrm.org/route/v1/driving",
}
if settings_path.exists():
    print("Existing private settings retained.")
else:
    descriptor = os.open(settings_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(settings, stream)
    print("Private settings created.")
```

4. In **Web → Add a new web app**, use the free assigned domain, **Manual configuration**, and the same Python version as the virtual environment. Set Virtualenv to `/home/YOUR_USERNAME/.virtualenvs/minisession-desk`.
5. Replace the Web tab's WSGI configuration with the following. PythonAnywhere manages the worker; do not start `run.py` or `serve.py` in a console to publish the app.

```python
import json
import os
import sys
from pathlib import Path

project = Path.home() / "minisession-desk"
sys.path.insert(0, str(project))
settings_path = Path.home() / ".config" / "minisession-desk" / "environment.json"
with settings_path.open() as stream:
    settings = json.load(stream)
for key, value in settings.items():
    os.environ[key] = str(value)

from app import create_app
application = create_app()
```

6. Leave the free plan at **one web worker**. In the Web tab, enable **Force HTTPS**, save, and reload. Keep the default Flask static route, or map only `/static/` to `/home/YOUR_USERNAME/minisession-desk/static`. Never expose the data or settings directories.
7. Perform the checks below. If free hosting cannot run the full application reliably, use the local version; paid hosting is not needed for the final demo.

## Hosted verification and future redeployments

- Open the assigned HTTPS URL and `/health`; confirm HTTP redirects to HTTPS.
- Register a fictional photographer, publish a future event and book from a separate client browser session. Confirm comments stay private and a duplicate booking is rejected.
- Check another owner's access is refused and a private receipt is not visible in an unrelated browser session.
- Calculate travel to a complete Greater Montréal address and an outside-region address. Verify the resolved address and fee. A provider failure must show an error rather than guessed distance or free travel.
- Reload the web application, sign in again and verify the same account, event and booking remain. JSON is stored outside the checkout in `~/minisession-data/data.json`.
- Check phone-width layout and keyboard navigation. Record actual results and the public URL in the report/checklist only after these checks pass.

Keep private backups outside the repository using `scripts/backup_data.py`. Use one process/one worker: the JSON lock does not coordinate multiple processes. Keep the local project and its private data available for the presentation.

## Booking confirmation emails

This feature was added after the frozen `final` release. PythonAnywhere's free host can reach Gmail SMTP: an encrypted connection to `smtp.gmail.com:587` was verified on December 3, 2026. No paid email service is required. Gmail account limits and spam filtering still apply.

Each sender must authorize the **same email address registered on their photographer account**. The app never substitutes a different photographer's credentials or spoofs the `From` address. The free-host setup below supports Gmail and Google-hosted mail with app passwords; other providers may require a different supported integration. An invented `.test` address cannot send real email.

1. In the photographer's Google account, enable two-step verification and create an app password named **MiniSession Desk** at https://myaccount.google.com/apppasswords . Some managed/protected accounts do not offer app passwords. Never put the app password in chat, source code, booking data or a shell command.
2. In the PythonAnywhere Bash console, run:

```bash
cd ~/minisession-desk
~/.virtualenvs/minisession-desk/bin/python scripts/configure_email.py
```

3. Enter the photographer's registered email. Paste their Google app password at the hidden prompt and press Enter. The script verifies Gmail authentication without sending mail. It preserves existing private settings and saves sender credentials in `~/.config/minisession-desk/smtp-accounts.json` with permissions `600`; the directory is `700`. `environment.json` stores only that file path and SMTP host/port. Repeat for any other authorized photographer.
4. Reload the application from PythonAnywhere's **Web** tab. The photographer dashboard should show the configured sender address.
5. Make a test booking using an email address you control. Confirm the receipt reports an email sent, then check the inbox/spam folder and the message's actual `From` and `Reply-To` addresses. A client-location request should say review is pending; the final confirmation follows approval. Old bookings are not emailed in bulk; use **Send booking email** for a specific booking if needed.

The application saves the booking before SMTP and performs network calls outside the JSON lock. Delivery failures preserve the reservation and show a warning. Only the owning photographer can resend, with CSRF protection and a short cooldown. SMTP acceptance means the provider accepted the message, not proof that the client read or received it. If a send times out, check the inbox before resending to avoid duplicates. Existing receipt authorization stays session-bound: emails contain the details, not unrestricted receipt links.

The JSON data has no mail passwords. Tests disable environment-based SMTP configuration and use a fake transport. Revoking the Google app password stops future sends; changing the Google account password can also revoke it. Configure a replacement privately and reload when needed. There is no cancellation/contact-edit email or automatic retry queue in this version.

References: [PythonAnywhere SMTP guidance](https://help.pythonanywhere.com/pages/SMTPForFreeUsers/), [Google app-password guidance](https://support.google.com/mail/answer/185833?hl=en).

## Other hosts

On a host with persistent writable storage, `python serve.py` runs one Waitress process. Set a permanent environment secret, `COOKIE_SECURE=1`, `URL_SCHEME=https`, the exact `TRUSTED_HOSTS`, and `DATA_PATH` on persistent storage. The host may supply `HOST` and `PORT`. The optional Dockerfile supplies a non-root container but has not been built here.

Render's free web service loses local-file changes on restart, redeploy and idle shutdown; a persistent disk requires paid compute. It is therefore not the chosen free option for this JSON application. No paid upgrade is required or selected.

## Official references

- https://www.pythonanywhere.com/pricing/
- https://help.pythonanywhere.com/pages/FreeAccountsFeatures/
- https://help.pythonanywhere.com/pages/DiskQuota/
- https://help.pythonanywhere.com/pages/Flask/
- https://help.pythonanywhere.com/pages/EnvironmentVariables/
- https://help.pythonanywhere.com/pages/HTTPSSetup/
- https://help.pythonanywhere.com/pages/ForcingHTTPS/
- https://www.pythonanywhere.com/whitelist/
- https://render.com/docs/free
- https://flask.palletsprojects.com/en/stable/deploying/waitress/
