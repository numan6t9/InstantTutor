import os
from collections import defaultdict, deque
from time import monotonic
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

import finance
import marketplace
import security
from db import audit, dump, get, insert, need, notify, one, rows, run, settings, update
from security import DB, Admin, User, matches, origin

app = FastAPI(title="InstantTutor", version="1")
for module in (security, finance, marketplace):
    app.include_router(module.router, prefix="/api/v1")
limits = defaultdict(deque)


@app.middleware("http")
async def protect(req: Request, call_next):
    if req.method == "POST":
        if req.headers.get("origin") != origin or req.headers.get("x-instant") != "1":
            return JSONResponse({"detail": "Untrusted request"}, 403)
        if int(req.headers.get("content-length", 0)) > 5200000:
            return JSONResponse({"detail": "Request too large"}, 413)
        auth = req.url.path.endswith(("/login", "/register", "/forgot"))
        q = limits[req.client.host, auth]
        while q and q[0] < monotonic() - 60:
            q.popleft()
        if len(q) >= (15 if auth else 120):
            return JSONResponse({"detail": "Please retry in one minute"}, 429)
        q.append(monotonic())
    r = await call_next(req)
    r.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
        }
    )
    return r


@app.exception_handler(IntegrityError)
async def conflict(req, exc):
    return JSONResponse(
        {
            "detail": "Duplicate record or unavailable time. Refresh and check your details."
        },
        409,
    )


@app.get("/api/v1/ready")
def ready(c=DB):
    return one(c, "select version_num from alembic_version")


@app.get("/api/v1/config")
def config(c=DB):
    return {
        "brand": one(c, "select data from branding_versions order by id desc limit 1")[
            "data"
        ],
        "settings": settings(c),
    }


class Brand(BaseModel):
    name: marketplace.Short
    tagline: marketplace.Short
    primary: str = Field(pattern="^#[a-fA-F0-9]{6}$")
    secondary: str = Field(pattern="^#[a-fA-F0-9]{6}$")
    logo: UUID | None = None
    dark: UUID | None = None
    icon: UUID | None = None


@app.post("/api/v1/brand")
def publish(d: Brand, c=DB, u=Admin):
    for key in (d.logo, d.icon, d.dark):
        finance.evidence(c, key, u, "brand")
    v = insert(c, "branding_versions", data=d.model_dump_json())
    audit(c, u["id"], "Brand published", v["id"])
    return v


class Settings(BaseModel):
    advance: int = Field(ge=1, le=99)
    commission: int = Field(ge=0, le=99)
    minimum: int = Field(ge=1, le=100000)
    hold: int = Field(ge=1, le=1440)
    verification: int = Field(ge=1, le=1440)
    bkash: str = Field(pattern="^(01[3-9][0-9]{8})?$")
    nagad: str = Field(pattern="^(01[3-9][0-9]{8})?$")
    announcement: str = ""
    support: str = ""
    cancellation: str
    refund: str
    password: str


@app.post("/api/v1/settings")
def configure(d: Settings, c=DB, u=Admin):
    need(matches(u, d.password))
    data = d.model_dump(exclude={"password"})
    audit(c, u["id"], "Settings", dump(data))
    update(c, "platform_settings", 1, data=dump(data))
    return {"ok": True}


@app.post("/api/v1/users/{i}")
def manage(i: int, d: finance.Decision, u=Admin, c=DB):
    need(not get(c, "users", i)["admin"] and d.action in ("Suspend", "Restore", "Warn"))
    if d.action == "Warn":
        notify(c, i, d.note)
    else:
        update(c, "users", i, disabled=d.action == "Suspend")
        run(c, "delete from user_sessions where owner=:i", i=i)
    audit(c, u["id"], d.action, i)
    return {"ok": True}


@app.post("/api/v1/read")
def read(c=DB, u=User):
    run(c, "update notifications set seen=true where owner=:i", i=u["id"])
    return {"ok": True}


@app.get("/api/v1/dashboard")
def dashboard(c=DB, u=User):
    finance.expire(c)
    i = u["id"]
    admin = u["admin"]
    t = security.get_tutor(c, i)
    tutor = t and t["status"] == "Approved"

    def query(sql):
        return rows(c, sql, i=i, a=admin, t=bool(tutor))

    data = dict(
        user={
            k: u[k] for k in ("id", "name", "email", "phone", "institution", "admin")
        },
        application=t,
        sessions=query(
            "select expires from user_sessions where owner=:i and expires>now() order by expires desc"
        ),
        bookings=query(
            "select b.*,s.name student_name,t.name tutor_name from bookings b join users s on b.student=s.id join users t on b.tutor=t.id where :a or student=:i or tutor=:i order by b.id desc"
        ),
        payments=query(
            "select p.* from payments p join bookings b on b.id=p.booking where :a or student=:i order by p.id desc"
        ),
        disputes=query(
            "select d.* from disputes d join bookings b on b.id=d.booking where :a or student=:i or tutor=:i"
        ),
        messages=query(
            "select m.* from dispute_messages m join disputes d on d.id=m.dispute join bookings b on b.id=d.booking where :a or student=:i or tutor=:i order by m.id"
        ),
        reviews=query(
            "select r.* from reviews r join bookings b on b.id=r.booking where :a or student=:i or tutor=:i"
        ),
        notifications=query(
            "select * from notifications where owner=:i order by id desc limit 100"
        ),
        problems=query(
            "select id,title,details,starts,minutes,budget,status,attachment,student=:i mine from problem_posts where :a or student=:i or (:t and status='Open') order by id desc"
        ),
        interests=query(
            "select a.*,u.name,u.institution from tutor_interests a join problem_posts p on p.id=a.problem join users u on u.id=a.tutor where :a or student=:i or tutor=:i"
        ),
        slots=query(
            "select * from tutor_availability where tutor=:i and ends>now() order by starts"
        ),
        withdrawals=query(
            "select * from withdrawal_requests where :a or tutor=:i order by id desc"
        ),
        ledger=query(
            "select * from wallet_transactions where :a or tutor=:i order by id desc"
        ),
        wallets=query("select * from wallets where :a or tutor=:i"),
    )
    if admin:
        data.update(
            users=query(
                "select id,name,email,phone,institution,disabled,created from users where not admin"
            ),
            applications=query("select * from tutor_applications"),
            versions=query("select * from branding_versions order by id desc"),
            audit=query("select * from admin_audit_logs order by id desc limit 200"),
            trends=query(
                """select period, date_trunc(period,created at time zone 'Asia/Dhaka')::date as starts,sum(commission)::bigint as commission,sum(cash)::bigint as cash from wallet_transactions cross join (values ('day'),('week'),('month')) as windows(period) group by 1,2 order by 2 desc"""
            ),
            reconciliation=query(
                """select b.id booking,coalesce(paid,0)-coalesce(r.amount,0)-coalesce(w.cash,0) variance from bookings b left join (select booking,sum(amount) paid from payments where status='Verified' group by booking) p on b.id=p.booking left join refunds r on r.booking=b.id left join (select booking,sum(cash) cash from wallet_transactions group by booking) w on w.booking=b.id where coalesce(paid,0)-coalesce(r.amount,0)<>coalesce(w.cash,0)"""
            ),
            refunds=query("select * from refunds"),
        )
    return data


@app.post("/api/v1/revoke")
def revoke(request: Request, c=DB, u=User):
    run(
        c,
        "delete from user_sessions where owner=:i and token<>:k",
        i=u["id"],
        k=security.digest(request.cookies["sid"]),
    )
    audit(c, u["id"], "Revoke other sessions", u["id"])
    return {"ok": True}


class Mobile(BaseModel):
    phone: marketplace.Phone
    password: str


@app.post("/api/v1/mobile")
def mobile(d: Mobile, c=DB, u=User):
    need(matches(u, d.password))
    update(c, "users", u["id"], phone=d.phone)
    audit(c, u["id"], "Mobile changed", u["id"])
    return {"ok": True}


if os.getenv("STATIC_DIR"):
    from fastapi.staticfiles import StaticFiles

    app.mount(
        "/", StaticFiles(directory=os.environ["STATIC_DIR"], html=True), name="web"
    )
