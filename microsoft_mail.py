"""Microsoft's delegated Mail.Send flow. No password collection or app-only access."""
import json
import urllib.error
import urllib.request
from urllib.parse import urlparse

import msal
import requests

from email_transport import EmailSetupError
from mailer import EmailDeliveryError


SCOPES = ["User.Read", "Mail.Send"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class MicrosoftMail:
    def __init__(self, client_id="", client_secret="", redirect_uri="", enabled=True):
        self.client_id, self.client_secret, self.redirect_uri = client_id, client_secret, redirect_uri
        self.enabled = enabled
        self.opener = urllib.request.build_opener(NoRedirect())

    @property
    def ready(self):
        url = urlparse(self.redirect_uri)
        return bool(self.client_id and self.client_secret and url.scheme == "https" and url.hostname
                    and not url.query and not url.fragment)

    def _client(self, cache):
        if not self.ready or not self.enabled:
            raise EmailSetupError("Microsoft connection needs the site operator's one-time app registration.")
        return msal.ConfidentialClientApplication(self.client_id, client_credential=self.client_secret,
            authority="https://login.microsoftonline.com/common", token_cache=cache,
            timeout=10, enable_pii_log=False)

    def begin(self, email):
        try:
            flow = self._client(msal.SerializableTokenCache()).initiate_auth_code_flow(
                scopes=SCOPES, redirect_uri=self.redirect_uri, login_hint=email,
                response_mode="form_post", prompt="select_account")
            if "auth_uri" not in flow or "state" not in flow:
                raise ValueError()
            return flow
        except (requests.RequestException, ValueError):
            raise EmailSetupError("Microsoft sign-in is temporarily unavailable. Please try again.") from None

    def _graph(self, endpoint, token, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request("https://graph.microsoft.com/v1.0/" + endpoint,
            data=body, headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
            method="POST" if body is not None else "GET")
        try:
            with self.opener.open(request, timeout=10) as response:
                if body is not None:
                    if response.status != 202:
                        raise ValueError()
                    return None
                if response.status != 200:
                    raise ValueError()
                raw = response.read(65537)
                if len(raw) > 65536:
                    raise ValueError()
                return json.loads(raw)
        except (OSError, ValueError, urllib.error.URLError):
            raise EmailDeliveryError("microsoft_unavailable") from None

    def finish(self, flow, response, expected_email):
        try:
            cache = msal.SerializableTokenCache()
            client = self._client(cache)
            result = client.acquire_token_by_auth_code_flow(flow, response)
            if not result.get("access_token"):
                raise EmailSetupError("Microsoft connection was not approved. You can try again.")
            profile = self._graph("me?$select=mail,userPrincipalName", result["access_token"])
            mailbox = (profile.get("mail") or profile.get("userPrincipalName") or "").lower()
            if mailbox != expected_email.lower():
                raise EmailSetupError("Choose the Microsoft mailbox with the same email as your photographer account.")
            accounts = client.get_accounts()
            if len(accounts) != 1:
                raise ValueError()
            return {"provider": "microsoft", "email": expected_email,
                    "cache": cache.serialize(), "account_id": accounts[0]["home_account_id"]}
        except (requests.RequestException, ValueError, KeyError, EmailDeliveryError):
            raise EmailSetupError("Microsoft connection could not be completed. Please start again.") from None

    def send(self, connection, message):
        try:
            cache = msal.SerializableTokenCache()
            cache.deserialize(connection["cache"])
            client = self._client(cache)
            account = next((a for a in client.get_accounts() if a["home_account_id"] == connection["account_id"]), None)
            result = client.acquire_token_silent(SCOPES, account=account)
            if not result or not result.get("access_token"):
                raise EmailDeliveryError("reconnect")
            self._graph("me/sendMail", result["access_token"], {"message": {
                "subject": str(message["Subject"]),
                "body": {"contentType": "Text", "content": message.get_content()},
                "toRecipients": [{"emailAddress": {"address": message["To"].addresses[0].addr_spec}}],
                "replyTo": [{"emailAddress": {"address": connection["email"]}}]}, "saveToSentItems": True})
            return cache.serialize()
        except (requests.RequestException, ValueError, KeyError, EmailSetupError):
            raise EmailDeliveryError("reconnect") from None
