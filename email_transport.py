"""TLS-only SMTP with public-address pinning for user-selected mail servers."""
import ipaddress
import re
import smtplib
import socket
import ssl

from mailer import EmailDeliveryError, mailbox


class EmailSetupError(Exception):
    pass


def smtp_settings(form, owner_email, gmail_only=False):
    mailbox(owner_email)
    provider = form.get("provider")
    if provider not in ("gmail", "smtp"):
        raise EmailSetupError("Choose Gmail or another SMTP provider.")
    if provider == "gmail":
        host, port, username = "smtp.gmail.com", 587, owner_email
        password = "".join(form.get("smtp_password", "").split())
        if not re.fullmatch(r"[A-Za-z]{16}", password):
            raise EmailSetupError("Enter the 16-letter Google app password. Spaces between groups are accepted.")
    else:
        host = form.get("smtp_host", "").strip().lower().rstrip(".")
        port = {"587": 587, "465": 465}.get(form.get("smtp_port", "587"))
        username = form.get("smtp_username", "").strip() or owner_email
        password = form.get("smtp_password", "")
        if (not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host)
                or port is None):
            raise EmailSetupError("Enter your provider's SMTP hostname and choose port 587 or 465.")
        if not password or len(password) > 1024 or not username or len(username) > 254 or any(c in username for c in "\r\n"):
            raise EmailSetupError("Enter the SMTP username and app password supplied by your email provider.")
        if host in ("smtp-mail.outlook.com", "smtp.office365.com", "outlook.office365.com"):
            raise EmailSetupError("Use Connect with Microsoft for Outlook, Hotmail or Microsoft 365.")
    if gmail_only and host != "smtp.gmail.com":
        raise EmailSetupError("This website's current hosting plan permits Gmail SMTP only. Other SMTP providers require a host that allows their mail servers.")
    return {"provider": provider, "email": owner_email, "host": host, "port": port,
            "username": username, "password": password}


def public_socket(host, port, timeout):
    """Resolve once, reject every non-public result, and connect to that exact IP."""
    if port not in (465, 587):
        raise OSError("Unsupported SMTP port")
    addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    ips = [ipaddress.ip_address(item[4][0]) for item in addresses]
    if not addresses or any(not ip.is_global or ip.is_multicast or ip.is_reserved for ip in ips):
        raise OSError("SMTP requires a public server")
    # Prefer IPv4 on hosts without IPv6 egress; bound connection attempts.
    addresses.sort(key=lambda item: item[0] != socket.AF_INET)
    for family, kind, protocol, _, address in addresses[:2]:
        connection = socket.socket(family, kind, protocol)
        connection.settimeout(timeout)
        try:
            connection.connect(address)
            return connection
        except OSError:
            connection.close()
    raise OSError("SMTP server unavailable")


class PublicSMTP(smtplib.SMTP):
    def _get_socket(self, host, port, timeout):
        return public_socket(host, port, timeout)


class PublicSMTPSSL(smtplib.SMTP_SSL):
    def _get_socket(self, host, port, timeout):
        raw = public_socket(host, port, timeout)
        try:
            return self.context.wrap_socket(raw, server_hostname=host)
        except Exception:
            raw.close()
            raise


class SMTPTransport:
    def __init__(self, enabled=True):
        self.enabled = enabled

    def send(self, settings, message):
        if not self.enabled:
            raise EmailDeliveryError("network_disabled")
        connection = None
        try:
            context = ssl.create_default_context()
            if settings["port"] == 465:
                connection = PublicSMTPSSL(settings["host"], 465, timeout=10, context=context)
            else:
                connection = PublicSMTP(settings["host"], 587, timeout=10)
                connection.ehlo()
                connection.starttls(context=context)
            connection.ehlo()
            connection.login(settings["username"], settings["password"])
            recipient = message["To"].addresses[0].addr_spec
            if connection.send_message(message, from_addr=settings["email"], to_addrs=[recipient]):
                raise EmailDeliveryError("failed")
        except (smtplib.SMTPException, OSError, ValueError):
            raise EmailDeliveryError("failed") from None
        finally:
            if connection:
                try:
                    connection.quit()
                except (smtplib.SMTPException, OSError):
                    try:
                        connection.close()
                    except OSError:
                        pass
