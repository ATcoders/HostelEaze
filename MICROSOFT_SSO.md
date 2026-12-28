# Microsoft Entra ID Single-Tenant SSO — HostelEase

This branch adds a Microsoft 365 sign-in button. The university-maintained directory remains authoritative: **users are NOT auto-created, roles are NOT derived from Microsoft claims, and knowing a university domain is NOT sufficient for access.**

## Microsoft Entra admin setup

1. Sign in at https://entra.microsoft.com/ with an institution-authorized Microsoft Entra administrator or app registration account.
2. Navigate Identity > Applications > App registrations > New registration.
3. Name it "HostelEase – University Housing".
4. Choose "Accounts in this organizational directory only (Single tenant)".
5. Under Redirect URI choose the Web platform and add exactly http://localhost:5173/api/auth/microsoft/callback for Windows development.
6. Register the app. From Overview record Application (client) ID and Directory (tenant) ID. Both must be GUIDs.
7. In Certificates & secrets > Client secrets, create a new secret. Securely copy its VALUE (not Secret ID). Never put the secret in Git.
8. Under Authentication verify the Web redirect URL; do not enable implicit grant. The sign-in uses OIDC scopes openid profile email, without Graph API access. Your tenant may require administrator consent.
9. For the deployed app add a separate Web redirect URI https://YOUR-UNIVERSITY-HOST/api/auth/microsoft/callback and set ORIGIN to https://YOUR-UNIVERSITY-HOST (the exact HTTPS host).
10. The university IT team should decide who can use the Entra app, and may enforce User assignment required. HostelEase separately verifies imported university users and enabled status.

## Configure on Windows

Back up MySQL first. Pull the feature branch and stop both servers.

In Windows CMD:

    cd /d D:\HostelEase\hostel-system\backend
    .venv\Scripts\python migrate_microsoft.py

This non-destructively adds a nullable, unique Microsoft object ID column to existing users. SQLAlchemy create_all does not alter existing tables.

Edit backend\.env (private; excluded from Git) and append the following with real Microsoft credentials:

    ENTRA_TENANT_ID=YOUR-TENANT-GUID
    ENTRA_CLIENT_ID=YOUR-APP-GUID
    ENTRA_CLIENT_SECRET=YOUR-SECRET-VALUE
    ENTRA_REDIRECT_URI=http://localhost:5173/api/auth/microsoft/callback
    ALLOW_PASSWORD_LOGIN=false
    ALLOW_EMAIL_REGISTRATION=false

Keep DEV_MODE=true and ORIGIN=http://localhost:5173 when testing locally. In development the password demo and email OTP registration remain available for testing irrespective of these two toggles. In production set DEV_MODE=false, use HTTPS for ORIGIN and redirect URI, and retain both toggles false.

Start the API and Vite using start.cmd. Open http://localhost:5173 and select Sign in with Microsoft. The button is disabled until all required Entra settings are configured. An institutional Microsoft account alone cannot register: administrator directory entries must already exist.

## How authorization works

The FastAPI server performs OAuth authorization code flow with PKCE and a confidential client secret. It validates the Microsoft-signed ID token signature using tenant JWKS and checks issuer, audience, tenant ID, expiration, nonce and Entra object ID. It looks up the exact normalized email/UPN in the pre-imported users table. On first authorized login, it links the verified Microsoft object ID to that row; on future logins a different object ID is rejected. Role and hostel block permissions come only from the existing database. No Microsoft passwords enter HostelEase. Login is completed by a two-hour HttpOnly application session cookie.

When editing a student's or warden's institutional email via admin, the old Microsoft binding is cleared, and their sessions are invalidated. Verify identity with university IT before changing staff email records.

The current implementation does not use Microsoft Graph. If an institution's preferred_username is not its directory email, IT must align the official directory record before enabling that account. Do not disable identity checks or map users purely by their email domain.

## Existing seeded administrator identity

If you already used the demo initialization, the administrator is admin@campus.edu. Changing ADMIN_EMAIL in .env alone will NOT change the existing database user. After the Microsoft schema migration, have your authorized database operator verify the administrator's college Microsoft email and run:

    cd /d D:\\HostelEase\\hostel-system\\backend
    .venv\\Scripts\\python set_admin_email.py verified.admin@yourcollege.edu

The command requires typing the exact new email to confirm and invalidates existing sessions. It changes no permissions or roles. Do not replace this step with direct user self-registration. Wardens are provisioned using the admin Wardens page: in production the password field may be empty for Microsoft-only users; the existing block assignments and permissions still apply.

## Repair existing demo login

The original setup_demo.py intentionally aborts if backend\.env or the database already exists. This is why rerunning it does not reliably fix missing seed accounts. With DEV_MODE=true and a demo-policy database only, run:

    cd /d D:\HostelEase\hostel-system\backend
    .venv\Scripts\python migrate_microsoft.py
    .venv\Scripts\python repair_demo.py

This provisions missing fictional accounts without overwriting existing passwords. Demo login: s1@campus.edu, password CampusDemo!26. If an existing fictional demo account STILL rejects its password, explicitly run:

    .venv\Scripts\python repair_demo.py --reset-demo-passwords

This resets only known demo user passwords and invalidates their previous sessions. Never run it on a production database.

## Test and security boundaries

- In backend: python -m unittest discover -s tests -v
- In frontend: npm ci && npm run build
- GitHub Actions on this branch runs the same offline checks.
- End-to-end Microsoft sign-in requires an actual Entra application and tenant credentials. Unit tests alone do not verify a live Microsoft login.
- A personal outlook.com account is not eligible for a single-tenant university Entra login.
- Production deployments require a real university directory import, TLS, secure secret storage and institution IT authorization. Avoid placing secrets in Git or screenshots.
- HostelEase logout invalidates only its own session, not the Microsoft 365 browser session.
