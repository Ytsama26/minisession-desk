"""Google Identity Services login, separate from permission to send email."""
import hmac
import re
import secrets
import time
from threading import RLock

from google.auth import exceptions as google_errors
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from validation import ValidationError, email_field


class GoogleSignInError(Exception):
    pass


class GoogleSignIn:
    def __init__(self, client_id="", enabled=True):
        self.client_id = client_id
        self.enabled = enabled
        self._nonces = {}
        self._lock = RLock()
        self._certificates = None
        self._certificates_until = 0

    @property
    def ready(self):
        return bool(re.fullmatch(r"[0-9]+-[a-zA-Z0-9_-]+\.apps\.googleusercontent\.com", self.client_id))

    def issue_nonce(self, previous=None):
        if not self.ready:
            return None
        now = time.time()
        with self._lock:
            self._nonces = {n: expires for n, expires in self._nonces.items() if expires > now}
            if previous in self._nonces:
                return previous
            if len(self._nonces) >= 2048:
                return None  # Keep password login available if too many flows are open.
            nonce = secrets.token_urlsafe(32)
            self._nonces[nonce] = now + 600
            return nonce

    def _request_certificates(self, url, method="GET", **kwargs):
        # Only public Google signing certificates are fetched; no ID token is sent.
        if not self.enabled:
            raise GoogleSignInError("Google sign-in is not enabled in this environment.")
        if url != "https://www.googleapis.com/oauth2/v1/certs" or method != "GET":
            raise GoogleSignInError("Google sign-in could not be verified.")
        with self._lock:
            if self._certificates and self._certificates_until > time.time():
                return self._certificates
        result = Request()(url, method="GET", timeout=10)
        if result.status == 200:
            max_age = re.search(r"max-age=(\d+)", result.headers.get("cache-control", ""))
            seconds = min(int(max_age[1]), 300) if max_age else 0
            with self._lock:
                self._certificates, self._certificates_until = result, time.time() + seconds
        return result

    def _verify_token(self, credential):
        return id_token.verify_oauth2_token(credential, self._request_certificates, self.client_id)

    def verify(self, credential, nonce):
        with self._lock:
            expires = self._nonces.pop(nonce, 0)
        if not self.ready or expires <= time.time() or not isinstance(credential, str) or not 1 <= len(credential) <= 16384:
            raise GoogleSignInError("This Google sign-in expired. Please try again.")
        try:
            claims = self._verify_token(credential)
            claim_nonce = claims.get("nonce", "")
            subject = claims.get("sub")
            if (not isinstance(claim_nonce, str) or not hmac.compare_digest(claim_nonce.encode(), nonce.encode())
                    or claims.get("email_verified") is not True
                    or not isinstance(subject, str) or not subject.isascii() or not 1 <= len(subject) <= 255):
                raise ValueError()
            email = email_field({"email": claims.get("email", "")})
            name = claims.get("name")
            name = name.strip()[:80] if isinstance(name, str) else ""
            return {"subject": subject, "email": email, "name": name or email.split("@")[0][:80]}
        except (ValueError, TypeError, AttributeError, ValidationError, google_errors.GoogleAuthError):
            raise GoogleSignInError("Google sign-in could not be verified. Please try again or use your email and password.") from None
