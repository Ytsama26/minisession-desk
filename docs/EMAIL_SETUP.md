# Photographer email connections

Photographers open **Dashboard → Connect your email**. Each connection belongs to the signed-in photographer ID and must send from that account's registered email address. Registering a photographer account does not itself authorize email delivery. New bookings and review updates use the connected sender; failed delivery never removes a booking. Existing bookings can be resent from the photographer dashboard.

## Gmail

1. Enable Google 2-Step Verification and create an [app password](https://myaccount.google.com/apppasswords) for the photographer mailbox. Some Google accounts or organizations do not permit app passwords.
2. Enter it privately on the HTTPS email settings page. Never put it in a repository, report, chat, command line, or screenshot.
3. Retrieve the six-digit code from that same mailbox and enter it within ten minutes. Until verification succeeds, an existing connection stays active.
4. Use **Send me a test email** and confirm receipt. A provider accepting mail is not proof of inbox delivery.

Gmail SMTP is supported by PythonAnywhere's free hosting. Other providers' SMTP servers are blocked on that plan. `EMAIL_SMTP_MODE=gmail_only` enforces that limit in the server as well as the interface. It is detected automatically for `TRUSTED_HOSTS` containing `.pythonanywhere.com`; explicitly set it when using a custom domain on the free plan. Do not upgrade the hosting plan just to enable SMTP without the owner's authorization.

## Outlook, Hotmail and Microsoft 365

The implementation uses Microsoft sign-in and Microsoft Graph delegated `User.Read` and `Mail.Send`. It does not collect a Microsoft password or request inbox-reading or application-wide mail permissions. PythonAnywhere's HTTPS allowlist includes `login.microsoftonline.com` and `graph.microsoft.com`, so this flow does not need Outlook SMTP.

The website operator must first register the website's own application in a Microsoft Entra tenant. An ordinary Outlook/Hotmail mailbox by itself is insufficient. Microsoft options are hidden until valid app settings are supplied. Other SMTP options are hidden when the host is configured for Gmail only. The Microsoft feature must not be described as live-tested before a real consenting mailbox has connected and received a test email.

One-time operator setup:

1. Follow [Microsoft's app registration guide](https://learn.microsoft.com/en-us/graph/auth-register-app-v2). A tenant is required; Microsoft directs users without one to Azure's free-account setup. Review its current identity, payment-verification, and account requirements before signing up. This project does not create paid resources or require a Microsoft 365 subscription for personal Outlook mailboxes.
2. Register a **Web** application supporting **accounts in any organizational directory and personal Microsoft accounts**.
3. Set the Web redirect URI to the exact HTTPS URL `https://YOUR_HOST/settings/email/microsoft/callback`. Do not enable implicit grants or public-client flows.
4. Configure Microsoft Graph **delegated** `User.Read` and `Mail.Send`. Organizational policies may require administrator consent. MSAL also requests the standard identity and offline-access scopes needed to keep the authorized connection active.
5. Create a client secret. Privately set `MS_CLIENT_ID`, `MS_CLIENT_SECRET`, and `MS_REDIRECT_URI` in the host environment configuration outside the repository, then reload the web app. Record the secret's expiration and rotate it before expiry. Do not print it or pass it on a command line.
6. Sign in to the matching photographer account, choose **Connect with Microsoft**, and consent on Microsoft's site. Use the mailbox's primary address as the photographer address; a different alias may be rejected. Confirm delivery with **Send me a test email**.

The authorization response uses a POST callback, MSAL state/nonce/PKCE validation, a ten-minute server-side flow, and a Secure/HttpOnly/SameSite=None browser-binding cookie. Callback requests do not overwrite the normal login session. Sign-out, disconnect, and a newer connection attempt invalidate older unfinished flows. A refreshed token cache cannot restore a disconnected connection.

## Other SMTP providers

On a host that permits their mail servers, set `EMAIL_SMTP_MODE=public`. Photographers supply their provider's hostname, username and app password, choosing TLS on port 465 or STARTTLS on port 587. No unencrypted mode exists. The provider must allow sending from the registered photographer address. The same mailbox verification is required before activation. Microsoft SMTP hosts are rejected in favor of Microsoft sign-in.

Only public DNS addresses are allowed. The transport resolves once and pins the connection to a validated public address, rejecting private, loopback, link-local, multicast and reserved destinations. TLS still checks the original hostname and certificate.

## Storage, migration and operation

- Install `requirements.txt` in the same environment that serves the site. The additional runtime dependencies are cryptography, MSAL, and requests (including their pip-resolved dependencies).
- The encrypted `email-connections.enc` defaults to the directory containing `DATA_PATH`. Override `EMAIL_CONNECTIONS_PATH` if necessary. Keep production data outside the repository and web-served directories. Files are atomically replaced with mode 600; newly created parent directories use mode 700.
- The encryption key is derived from the stable server `SECRET_KEY` using a separate HKDF context. Keep that key private and stable; changing it makes existing connections unreadable and requires reconnecting accounts after the old vault is privately archived. An unreadable vault is never silently reset. The local runner stores its random key under the ignored `instance/` directory so local connections survive restarts.
- SMTP passwords, pending verification credentials and Microsoft token caches are encrypted on disk. They never appear in booking JSON, cookies, HTML, or application error messages. The service operator still controls the server and encryption key.
- `SMTP_ACCOUNTS_FILE`, when configured, imports existing authorized Gmail credentials once. A disconnect is not reversed by later restarts. The legacy private file is retained for rollback; after verifying the migration, the operator may remove its old secrets and unset this environment variable. Existing private backups may also contain old credentials.
- Disconnect deletes active saved credentials and pending authorizations. Revoke the app password or application permission at the provider to invalidate any retained backup credentials as well. Already in-flight messages may still finish.
- Setup and test requests are rate limited per photographer, and verification permits at most five code attempts. Test mail can only go to that photographer's own address. These controls do not replace provider sending limits.
- Keep one application process, as with the project's JSON booking store. File locking is in-process. Multiple workers require shared transactional storage and coordinated locking before deployment.
- Unit/integration tests replace mail and Microsoft network calls. `TESTING=True` disables real provider traffic by default. Live Gmail and Microsoft acceptance checks are separate from mocked tests.

Official references: [PythonAnywhere SMTP restrictions](https://www.pythonanywhere.com/forums/topic/35066/), [HTTPS allowlist](https://www.pythonanywhere.com/whitelist/), [Microsoft sendMail](https://learn.microsoft.com/en-us/graph/api/user-sendmail), [MSAL Python](https://msal-python.readthedocs.io/en/latest/), [Google app passwords](https://support.google.com/accounts/answer/185833).
