# Gmail OAuth setup

## 1. Enable the Gmail API

In the same GCP project, enable `gmail.googleapis.com`.

## 2. Configure the OAuth consent screen

Open Google Auth Platform / OAuth consent.

- App name: a personal label such as Gmail Intelligence
- User support email: your address
- Audience:
  - **Internal** if this is a Google Workspace organization and only org users will connect
  - **External** for a personal Gmail account
- If External, keep publishing status on **Testing** at first and add your Gmail address as a test user

## 3. Create an OAuth client

- Application type: Web application
- Authorized JavaScript origin: the n8n Cloud Run URL
- Authorized redirect URI: `https://YOUR-N8N-URL/rest/oauth2-credential/callback`

Download the client JSON and store it with `./scripts/configure_secrets.sh`. Do not commit it.

## 4. Scopes

Initial read-only set:

- `https://www.googleapis.com/auth/gmail.readonly`
- `https://www.googleapis.com/auth/gmail.send` for reports

`gmail.readonly` is a restricted scope. `gmail.send` is sensitive. A public production app needs Google verification. Restricted scopes can also require a security assessment if data is stored or transmitted through a server.

## 5. n8n credential

In n8n, create a Gmail OAuth2 credential using the client ID and secret. Connect it as `Gmail account`. Complete the consent flow as the test user.

## 6. Refresh-token lifetime

Refresh tokens do not last forever. They can expire or be revoked when:

- The consent screen is External + Testing: tokens expire after **7 days**
- The user changes a password on an account that granted Gmail scopes
- The user revokes access
- The token is unused for six months
- The account exceeds the refresh-token limit for that client

Re-consent in n8n when Gmail nodes start failing with `invalid_grant`.

## 7. Testing rules

Use synthetic mail or a dedicated test label. Do not archive, trash, or unsubscribe during testing. Keep `DRY_RUN=true`.
