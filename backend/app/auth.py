import secrets, hmac, smtplib, ssl, time
from datetime import timedelta
from email.message import EmailMessage
from fastapi import Response
from pydantic import BaseModel, EmailStr, Field
from .models import User, now
from .core import (
    APIRouter,
    DEV,
    Depends,
    HTTPException,
    SECRET,
    check,
    current,
    db,
    env,
    hasher,
    jwt,
    profile,
    save,
    select,
)

router = APIRouter(prefix="/auth")


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Register(BaseModel):
    email: EmailStr
    enrollment: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,40}$")


class Verify(Register):
    otp: str = Field(pattern=r"^\d{6}$")
    password: str = Field(min_length=12, max_length=128)


def digest(u, code):
    return hmac.digest(SECRET.encode(), f"{u.id}/{code}".encode(), "sha256").hex()


def issue_session(response: Response, u):
    token = jwt.encode(dict(sub=str(u.id), v=u.version, exp=int(time.time()) + 7200), SECRET, algorithm="HS256")
    response.set_cookie("session", token, max_age=7200, httponly=True, samesite="strict", secure=not DEV, path="/api")


def directory(s, p):
    return s.scalar(
        select(User)
        .where(
            User.enrollment == p.enrollment.upper(),
            User.email == p.email.lower(),
            User.role == "student",
            User.enabled,
            User.password.is_(None),
        )
        .with_for_update()
    )


@router.post("/register")
def register(p: Register, s=Depends(db)):
    check(DEV or env("ALLOW_EMAIL_REGISTRATION", "false").lower() == "true", "Use Microsoft sign-in", 403)
    u = directory(s, p)
    if not u:
        return {}
    check(
        not u.until or u.until < now() + timedelta(minutes=9),
        "Wait one minute before requesting another code",
        429,
    )
    code = f"{secrets.randbelow(1000000):06}"
    u.otp = digest(u, code)
    u.until = now() + timedelta(minutes=10)
    u.tries = 0
    if not DEV:
        message = EmailMessage()
        message["Subject"] = "Verify your HostelEase account"
        message["From"] = env("SMTP_FROM")
        message["To"] = u.email
        message.set_content(
            f"Your verification code is {code}. It expires in ten minutes."
        )
        try:
            with smtplib.SMTP(
                env("SMTP_HOST"), int(env("SMTP_PORT", "587")), timeout=10
            ) as client:
                client.starttls(context=ssl.create_default_context())
                client.login(env("SMTP_USER"), env("SMTP_PASSWORD"))
                client.send_message(message)
        except (OSError, smtplib.SMTPException):
            raise HTTPException(503, "Mail delivery failed")
    save(s, u, "Verification requested")
    return {"developmentCode": code} if DEV else {}


@router.post("/verify")
def verify(p: Verify, s=Depends(db)):
    check(DEV or env("ALLOW_EMAIL_REGISTRATION", "false").lower() == "true", "Use Microsoft sign-in", 403)
    u = directory(s, p)
    if (
        not u
        or not u.otp
        or u.until <= now()
        or u.tries >= 5
        or not hmac.compare_digest(u.otp, digest(u, p.otp))
    ):
        if u:
            u.tries += 1
            s.commit()
        raise HTTPException(400, "Invalid or expired code")
    u.password = hasher.hash(p.password)
    u.otp = None
    save(s, u, "Email verified")


dummy = hasher.hash(secrets.token_hex())


@router.post("/login")
def login(p: Login, response: Response, s=Depends(db)):
    check(DEV or env("ALLOW_PASSWORD_LOGIN", "false").lower() == "true", "Use Microsoft sign-in", 403)
    u = s.scalar(select(User).filter_by(email=p.email.lower()))
    try:
        valid = hasher.verify(u.password if u and u.password else dummy, p.password)
    except Exception:
        valid = False
    check(valid and u and u.enabled and u.password, "Invalid credentials", 401)
    issue_session(response, u)
    save(s, u, "Signed in")
    return profile(u)


@router.post("/logout")
def logout(response: Response, s=Depends(db), u=Depends(current)):
    u.version = User.version + 1
    response.delete_cookie("session", path="/api")
    save(s, u, "Signed out")
