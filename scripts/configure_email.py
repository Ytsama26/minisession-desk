"""Run privately on the hosting account to authorize a photographer's Gmail.

Never supply the app password in a command, chat message, or committed file.
This script verifies SMTP authentication but does not send any email.
"""
import argparse
import getpass
import json
import os
import re
import smtplib
import ssl
import sys
import tempfile
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mailer import mailbox
from storage import JsonStore


def private_write(path, value):
    """Atomic replacement with owner-only permissions, including existing files."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", help="Registered photographer email; the password is always prompted privately.")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        raise ValueError("Run this script in an interactive Bash console; password input must be hidden.")
    directory = Path.home() / ".config" / "minisession-desk"
    settings_path = directory / "environment.json"
    if not settings_path.is_file():
        raise ValueError("Set up the private hosting environment.json first, as described in docs/DEPLOYMENT.md.")
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    email = (args.email or input("Photographer email (same as the app account): ")).strip().lower()
    mailbox(email)
    data = JsonStore(settings["DATA_PATH"]).read()
    if not any(user["email"] == email for user in data["users"]):
        raise ValueError("No photographer account has that email. Use the address shown on the app dashboard.")
    print("Create a Google app password named MiniSession Desk for this email account.")
    print("Paste it below. Nothing will be displayed while you type or paste.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = "".join(getpass.getpass("Google app password: ").split())
    if not re.fullmatch(r"[a-zA-Z]{16}", password):
        raise ValueError("Use the 16-letter Google app password, not your normal account password.")
    # Authenticate only. Do not send messages to clients during setup.
    connection = smtplib.SMTP("smtp.gmail.com", 587, timeout=10)
    try:
        connection.ehlo()
        connection.starttls(context=ssl.create_default_context())
        connection.ehlo()
        connection.login(email, password)
    finally:
        connection.close()
    accounts_path = directory / "smtp-accounts.json"
    accounts = json.loads(accounts_path.read_text(encoding="utf-8")) if accounts_path.exists() else {}
    if not isinstance(accounts, dict):
        raise ValueError("Existing sender settings are invalid; ask the site operator to check them.")
    accounts[email] = password
    directory.chmod(0o700)
    private_write(accounts_path, accounts)
    settings.update(SMTP_ACCOUNTS_FILE=str(accounts_path), SMTP_HOST="smtp.gmail.com", SMTP_PORT="587")
    private_write(settings_path, settings)
    print("Gmail authentication succeeded. Sender saved privately. Reload the app from PythonAnywhere's Web tab.")
    print("Then make a test booking using your own email and check its receipt and inbox.")


if __name__ == "__main__":
    try:
        main()
    except smtplib.SMTPAuthenticationError:
        sys.exit("Gmail rejected the credentials. Check the account and app password. No sender settings were changed.")
    except (smtplib.SMTPException, OSError):
        sys.exit("Could not connect or save the sender settings. Check the host connection and private file permissions, then retry.")
    except (ValueError, KeyError, getpass.GetPassWarning) as problem:
        sys.exit(str(problem) if isinstance(problem, ValueError) else "Private email setup could not be completed.")
    except (KeyboardInterrupt, EOFError):
        sys.exit("Email setup cancelled.")
