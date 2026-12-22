import hashlib
import os
import secrets
import smtplib
from datetime import timedelta
from email.message import EmailMessage

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from pydantic import BaseModel, EmailStr, Field

from db import audit, engine, insert, need, notify, now, one, run, update

router = APIRouter()
ph = PasswordHasher()
origin = (
    os.getenv("ORIGIN") or os.getenv("RENDER_EXTERNAL_URL") or "http://localhost:3000"
)
remote = os.getenv("ENV", "local") != "local"
if not remote and origin not in (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3100",
):
    raise RuntimeError("Local email links require loopback origin")
if remote and not origin.startswith("https://"):
    raise RuntimeError("HTTPS required")


def transaction():
    with engine.begin() as c:
        yield c


DB = Depends(transaction, scope="function")


def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()


def matches(u, password):
    try:
        return ph.verify(u["password"], password)
    except VerificationError:
        return False


def current(request: Request, c=DB):
    u = one(
        c,
        "select u.* from users u join user_sessions s on u.id=s.owner where token=:t and expires>now() and not disabled",
        t=digest(request.cookies.get("sid", "")),
    )
    need(u, "Please log in", 401)
    return u


def active(u=Depends(current)):
    need(not u["rotate"], "Change your temporary password first")
    return u


User = Depends(active)


def administrator(u=User):
    need(u["admin"])
    return u


Admin = Depends(administrator)


def tutor(c=DB, u=User):
    t = get_tutor(c, u["id"])
    need(t and t["status"] == "Approved", "Tutor approval required")
    return t


Tutor = Depends(tutor)


def get_tutor(c, i):
    return one(c, "select * from tutor_applications where id=:i", i=i)


def send(email, subject, body):
    if os.getenv("RESEND_API_KEY"):
        import httpx

        response = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": "Bearer " + os.environ["RESEND_API_KEY"]},
            json={
                "from": os.environ["MAIL_FROM"],
                "to": [email],
                "subject": subject,
                "text": body,
            },
            timeout=10,
        )
        response.raise_for_status()
        return
    msg = EmailMessage()
    msg["From"] = os.environ["MAIL_FROM"]
    msg["To"] = email
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP_SSL(
        os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "465")), timeout=10
    ) as s:
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)


def issue(c, u, purpose, bg):
    need(
        not remote
        or (
            os.getenv("MAIL_FROM")
            and (os.getenv("SMTP_HOST") or os.getenv("RESEND_API_KEY"))
        ),
        "Email delivery is not configured",
        503,
    )
    token = secrets.token_urlsafe(32)
    run(c, "delete from tokens where owner=:i and purpose=:p", i=u["id"], p=purpose)
    insert(
        c,
        "tokens",
        owner=u["id"],
        purpose=purpose,
        token=digest(token),
        expires=now() + timedelta(minutes=30),
    )
    link = f"{origin}/#{purpose}={token}"
    if not remote and not (os.getenv("SMTP_HOST") or os.getenv("RESEND_API_KEY")):
        return {"localLink": link}
    name = one(c, "select data from branding_versions order by id desc limit 1")[
        "data"
    ]["name"]
    bg.add_task(send, u["email"], name + " · " + purpose, link)
    return {"ok": True}


class Signup(BaseModel):
    name: str = Field(min_length=2, max_length=90, pattern=r"\S")
    email: EmailStr
    phone: str = Field(pattern="^01[3-9][0-9]{8}$")
    institution: str = Field(min_length=2, max_length=160, pattern=r"\S")
    password: str = Field(min_length=10, max_length=128)
    confirm: str


@router.post("/register")
def register(d: Signup, bg: BackgroundTasks, c=DB):
    need(d.password == d.confirm, "Passwords differ", 422)
    u = insert(
        c,
        "users",
        name=d.name,
        email=d.email.lower(),
        phone=d.phone,
        institution=d.institution,
        password=ph.hash(d.password),
    )
    return issue(c, u, "verify", bg)


class Credentials(BaseModel):
    email: str = ""
    password: str = Field(default="", max_length=128)
    code: str = ""
    token: str = ""
    new: str = Field(default="", max_length=128)
    confirm: str = ""
    role: str = "Student"


@router.post("/login")
def login(d: Credentials, response: Response, c=DB):
    u = one(c, "select * from users where email=:e for update", e=d.email.lower())
    need(
        u
        and matches(u, d.password)
        and not u["disabled"]
        and u["admin"] == (d.role == "Admin"),
        "Invalid credentials",
        401,
    )
    need(u["verified"], "Verify your email first")
    if d.role == "Tutor":
        tutor(c, u)
    if u["mfa"] or (remote and u["admin"]):
        need(
            u["mfa"] and pyotp.TOTP(u["mfa"]).verify(d.code),
            "Authenticator code required",
        )
    key = secrets.token_urlsafe(32)
    insert(
        c,
        "user_sessions",
        token=digest(key),
        owner=u["id"],
        expires=now() + timedelta(hours=8),
    )
    response.set_cookie(
        "sid", key, httponly=True, secure=remote, samesite="strict", max_age=28800
    )
    audit(c, u["id"], "Login", d.role)
    return {"rotate": u["rotate"]}


@router.post("/logout")
def logout(request: Request, response: Response, c=DB):
    run(
        c,
        "delete from user_sessions where token=:t",
        t=digest(request.cookies.get("sid", "")),
    )
    response.delete_cookie("sid")
    return {"ok": True}


@router.post("/forgot")
def forgot(d: Credentials, bg: BackgroundTasks, c=DB):
    u = one(c, "select * from users where email=:e and not disabled", e=d.email.lower())
    if u and u["admin"] and not (os.getenv("SMTP_HOST") or os.getenv("RESEND_API_KEY")):
        return {"ok": True}
    return (
        issue(c, u, "reset" if u["verified"] else "verify", bg) if u else {"ok": True}
    )


def replace(c, u, d):
    need(
        len(d.new) >= 10 and d.new == d.confirm and not matches(u, d.new),
        "Choose a different password of at least 10 characters and confirm it",
        422,
    )
    update(c, "users", u["id"], password=ph.hash(d.new), rotate=False)
    for table in ["user_sessions", "tokens"]:
        run(c, f"delete from {table} where owner=:i", i=u["id"])
    audit(c, u["id"], "Password changed", u["id"])


@router.post("/password")
def password(d: Credentials, u=Depends(current), c=DB):
    need(matches(u, d.password), "Incorrect current password")
    replace(c, u, d)
    return {"ok": True}


@router.post("/redeem")
def redeem(d: Credentials, c=DB):
    t = one(
        c,
        "delete from tokens where token=:t and expires>now() returning *",
        t=digest(d.token),
    )
    need(t, "Invalid or expired link", 400)
    u = one(c, "select * from users where id=:i for update", i=t["owner"])
    if t["purpose"] == "verify":
        update(c, "users", u["id"], verified=True)
        notify(c, u["id"], "Email verified. Welcome to InstantTutor!")
    else:
        replace(c, u, d)
    return {"ok": True}


if __name__ == "__main__":
    email = os.environ["ADMIN_LOGIN"].lower()
    secret = os.getenv("ADMIN_TOTP")
    pwd = os.environ["ADMIN_TEMP"]
    if remote and (not secret or len(pwd) < 16 or "@" not in email):
        raise SystemExit("Set a recovery email, strong unique password and TOTP seed")
    with engine.begin() as c:
        insert(
            c,
            "users",
            name="Administrator",
            email=email,
            password=ph.hash(pwd),
            rotate=True,
            verified=True,
            admin=True,
            mfa=secret,
        )
