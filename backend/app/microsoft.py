"""Microsoft Entra ID single-tenant sign-in (server-side OIDC authorization code + PKCE)."""
import base64
import hashlib
import hmac
import re
import secrets
import time
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from .auth import issue_session
from .core import DEV, ORIGIN, SECRET, audit, check, db, env, select
from .models import User

router = APIRouter(prefix="/auth/microsoft")
FLOW_COOKIE = "hosteleaze_microsoft_flow"
TENANT = env("ENTRA_TENANT_ID", "").strip()
CLIENT = env("ENTRA_CLIENT_ID", "").strip()
CLIENT_SECRET = env("ENTRA_CLIENT_SECRET", "").strip()
REDIRECT = env("ENTRA_REDIRECT_URI", "").strip()
GUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def configured():
    return bool(TENANT and CLIENT and CLIENT_SECRET and REDIRECT)


def settings_valid():
    return (
        configured()
        and bool(GUID.fullmatch(TENANT))
        and bool(GUID.fullmatch(CLIENT))
        and REDIRECT == ORIGIN + "/api/auth/microsoft/callback"
        and (DEV or REDIRECT.startswith("https://"))
    )


def authority():
    return "https://login.microsoftonline.com/" + TENANT


def clear_flow(response):
    response.delete_cookie(FLOW_COOKIE, path="/api/auth/microsoft", samesite="lax", secure=not DEV)


def failure(reason):
    # Only known, non-sensitive codes are returned in the URL.
    response = RedirectResponse(ORIGIN + "/?sso_error=" + reason, status_code=303)
    clear_flow(response)
    return response


@router.get("/config")
def config():
    return {
        "microsoftEnabled": settings_valid(),
        "passwordLogin": DEV or env("ALLOW_PASSWORD_LOGIN", "false").lower() == "true",
        "emailRegistration": DEV or env("ALLOW_EMAIL_REGISTRATION", "false").lower() == "true",
    }


@router.get("/start")
def start():
    if not settings_valid():
        raise HTTPException(503, "Microsoft login is not configured")
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode()
    payload = jwt.encode(
        {"state": state, "nonce": nonce, "verifier": verifier, "exp": int(time.time()) + 600},
        SECRET,
        algorithm="HS256",
    )
    url = authority() + "/oauth2/v2.0/authorize?" + urlencode({
        "client_id": CLIENT,
        "response_type": "code",
        "redirect_uri": REDIRECT,
        "response_mode": "query",
        "scope": "openid profile email",
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    })
    response = RedirectResponse(url, status_code=302)
    response.set_cookie(
        FLOW_COOKIE, payload, max_age=600, httponly=True,
        secure=not DEV, samesite="lax", path="/api/auth/microsoft",
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def validate_claims(claims, nonce):
    """Verify institutional tenant, nonce and usable directory identity after signature validation."""
    if not hmac.compare_digest(str(claims.get("nonce", "")), nonce):
        raise ValueError("nonce")
    tid = claims.get("tid")
    if not isinstance(tid, str) or tid.lower() != TENANT.lower():
        raise ValueError("tenant")
    oid = claims.get("oid", "")
    if not isinstance(oid, str) or not GUID.fullmatch(oid):
        raise ValueError("object id")
    # Never accept a caller-supplied email or assign a role from Microsoft claims.
    email = claims.get("preferred_username") or claims.get("email") or ""
    if not isinstance(email, str) or not email.strip() or "@" not in email:
        raise ValueError("institutional username")
    return oid.lower(), email.strip().lower()


def verified_id_token(token, nonce):
    # Fixed single-tenant endpoint, not a URL supplied by an untrusted token.
    key = jwt.PyJWKClient(authority() + "/discovery/v2.0/keys").get_signing_key_from_jwt(token).key
    claims = jwt.decode(
        token, key, algorithms=["RS256"], audience=CLIENT,
        issuer=authority() + "/v2.0",
        options={"require": ["exp", "iat", "iss", "aud", "tid", "oid", "nonce"]},
        leeway=60,
    )
    return validate_claims(claims, nonce)


@router.get("/callback")
def callback(request: Request, code: str = "", state: str = "", error: str = "", s=Depends(db)):
    if not settings_valid():
        return failure("configuration")
    try:
        flow = jwt.decode(
            request.cookies.get(FLOW_COOKIE, ""), SECRET, algorithms=["HS256"],
            options={"require": ["state", "nonce", "verifier", "exp"]},
        )
        if not state or not hmac.compare_digest(state, flow["state"]):
            return failure("state")
        if error or not code:
            return failure("cancelled")
        with httpx.Client(timeout=12, follow_redirects=False) as client:
            response = client.post(
                authority() + "/oauth2/v2.0/token",
                data={
                    "grant_type": "authorization_code",
                    "client_id": CLIENT,
                    "client_secret": CLIENT_SECRET,
                    "redirect_uri": REDIRECT,
                    "code": code,
                    "code_verifier": flow["verifier"],
                    "scope": "openid profile email",
                },
            )
            response.raise_for_status()
            id_token = response.json()["id_token"]
        oid, email = verified_id_token(id_token, flow["nonce"])
    except (jwt.PyJWTError, httpx.HTTPError, ValueError, KeyError, TypeError):
        return failure("authentication")

    # The university's pre-imported directory is authoritative for BOTH eligibility and role.
    # No new users are created; no user can become a warden or admin by editing claims.
    user = s.scalar(select(User).where(User.email == email).with_for_update())
    if not user or not user.enabled or (user.microsoft_oid and user.microsoft_oid != oid):
        return failure("not_authorized")
    owner = s.scalar(select(User.id).where(User.microsoft_oid == oid, User.id != user.id))
    if owner:
        return failure("not_authorized")
    if user.role == "student" and (not user.enrollment or user.category not in ("boys", "girls")):
        return failure("not_authorized")

    if not user.microsoft_oid:
        user.microsoft_oid = oid
        user.version = (user.version or 0) + 1
    result = RedirectResponse(ORIGIN + "/", status_code=303)
    issue_session(result, user)
    clear_flow(result)
    audit(s, user, "Signed in with Microsoft Entra ID")
    s.commit()
    return result
