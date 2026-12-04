# Google account sign-in

Google account login and Gmail booking-email authorization are separate features. Signing in requests only identity information: the Google account identifier, verified email address and name. It never grants inbox access or permission to send email. Gmail sending continues to use the existing private email connection page.

## One-time website registration

1. In [Google Cloud Console](https://console.cloud.google.com/), create or select a project for MiniSession Desk. OAuth sign-in does not require deploying paid compute or turning on a billing trial. Review any Google account terms yourself.
2. Configure **Google Auth Platform → Branding** with the application name and a support email you control. Add the site's homepage and privacy page if requested. Choose **External** audience so photographers outside your account can sign in.
3. Create an OAuth client of type **Web application**. Set the authorized JavaScript origin to the exact site origin, for example `https://yedidiat.pythonanywhere.com` (no trailing path). For local testing add the local origin and port separately. Do not add wildcard or unrelated origins.
4. This implementation uses Google's popup/FedCM JavaScript callback and a same-origin POST. It requires the public **client ID**, not a client secret or downloaded credential JSON. No redirect URI is required for this callback mode. Do not share a client secret.
5. Set `GOOGLE_CLIENT_ID` in the private hosting environment configuration, outside the repository, and reload the web app. The login and registration pages show Google's official button only when a valid-looking client ID is configured. Add only the basic identity scopes (`openid`, email, profile); no Gmail API scope is needed.
6. Check Google's audience/publishing status. Testing may restrict access to configured test users; production access and branding verification are controlled by Google. Verify the actual account-picker/consent flow before declaring the feature live for all photographers.

## Account behavior

- New verified Google users receive a photographer account with no local password. They return using the same Google account.
- If an existing password account has the same email, the user must enter their existing MiniSession Desk password once to link Google. There is no automatic merge based only on an email claim.
- An already linked Google subject signs in to the same photographer ID and existing events. A changed Google email or conflicting subject is rejected for operator review, preserving the stored sender address.
- Existing email-and-password login remains available. Phone, Facebook, Apple and SSO options are not displayed because those integrations are not configured.
- Unconfigured Microsoft mail and unsupported SMTP options are hidden from the email settings page.

## Verification and security

The official Google Identity Services script renders the button. Its response is submitted in a same-origin form protected by the application's existing CSRF token. The ID token is never put in a URL, logged, or saved in a session or data file. Google's Python `google-auth` library verifies the signature, audience, issuer and expiration; the application also verifies the email and a ten-minute, single-use nonce bound to the browser session. Public signing certificates are fetched with a ten-second timeout and a short cache respecting Google's cache lifetime.

Only the login and registration pages permit Google's exact script/style/frame/connect origins in CSP. No inline scripts or unsafe evaluation are enabled. Pending nonces are bounded and stored in memory for the project's one-worker deployment. Restarting invalidates unfinished sign-in attempts; users can reload and try again. Multiple workers require a shared nonce store before deployment.

Server tests use synthetic Google identities plus locally signed JWTs to check signature, audience, issuer, expiration, nonce, replay prevention, account linking and isolation. Tests do not contact Google. Real sign-in and consent must be checked separately after the operator configures the client ID.

Official references: [Google setup](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid), [server token verification](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token), [button HTML API](https://developers.google.com/identity/gsi/web/reference/html-reference).
