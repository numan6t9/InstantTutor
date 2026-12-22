from datetime import timedelta
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter
from pydantic import AwareDatetime, BaseModel, Field

from db import audit, get, insert, need, notify, now, one, run, settings, update
from security import DB, Admin, Tutor, User

router = APIRouter()


def fee(rate, minutes):
    return (rate * minutes + 30) // 60


def pct(value, n):
    return (value * n + 50) // 100


def transition(c, b, status, **extra):
    i = b["id"]
    update(c, "bookings", i, status=status, **extra)
    insert(c, "booking_status_history", booking=i, status=status)
    if status in ("Expired", "Cancelled", "Refunded", "Completed"):
        run(c, "delete from reservations where booking=:i", i=i)
    if b["problem"]:
        update(c, "problem_posts", b["problem"], status=status)
    for owner in (b["student"], b["tutor"]):
        notify(c, owner, f"Booking #{i} · {status}")


def expire(c):
    from db import rows

    for b in rows(
        c,
        "select * from bookings where status='Awaiting advance' and expires<=now() for update skip locked",
    ):
        transition(c, b, "Expired")


def reserve(c, b, start, minutes):
    end = start + timedelta(minutes=minutes)
    need(
        start > now()
        and start.minute % 30 == 0
        and not start.second
        and not start.microsecond
        and minutes % 30 == 0,
        "Choose a future half-hour slot",
        422,
    )
    need(
        one(
            c,
            "select id from tutor_availability where tutor=:t and starts<=:s and ends>=:e for share",
            t=b["tutor"],
            s=start,
            e=end,
        ),
        "Outside availability",
        409,
    )
    run(c, "delete from reservations where booking=:i", i=b["id"])
    run(
        c,
        "insert into reservations select :t,slot,:i from generate_series(cast(:s as timestamptz),cast(:e as timestamptz)-interval '30 minutes',interval '30 minutes') slot",
        t=b["tutor"],
        i=b["id"],
        s=start,
        e=end,
    )


class Booking(BaseModel):
    tutor: int
    subject: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=3000)
    starts: AwareDatetime
    minutes: int = Field(ge=30, le=720)
    interest: int | None = None
    rate: int = Field(gt=0)


@router.post("/bookings")
def book(d: Booking, c=DB, u=User):
    expire(c)
    t = get(c, "tutor_applications", d.tutor)
    need(
        not u["admin"]
        and t["id"] != u["id"]
        and t["status"] == "Approved"
        and not t["paused"]
        and not get(c, "users", d.tutor, False)["disabled"]
    )
    rate = t["rate"]
    problem = None
    if d.interest:
        a = get(c, "tutor_interests", d.interest)
        p = get(c, "problem_posts", a["problem"])
        need(
            a["tutor"] == d.tutor
            and p["student"] == u["id"]
            and p["status"] == "Open"
            and a["starts"] == d.starts
            and p["minutes"] == d.minutes
        )
        rate = a["rate"]
        problem = p["id"]
    else:
        need(
            d.subject in t["details"]["subjects"].split(",")
            and d.topic in t["details"]["topics"].split(","),
            "Select an offered subject and topic",
            422,
        )
    need(rate == d.rate, "Rate changed. Refresh the profile", 409)
    s = settings(c)
    total = fee(rate, d.minutes)
    b = insert(
        c,
        "bookings",
        student=u["id"],
        tutor=d.tutor,
        problem=problem,
        subject=d.subject,
        topic=d.topic,
        description=d.description,
        starts=d.starts,
        ends=d.starts + timedelta(minutes=d.minutes),
        expires=min(now() + timedelta(minutes=s["hold"]), d.starts),
        rate=rate,
        estimate=total,
        advance=pct(total, s["advance"]),
        percent=s["advance"],
        commission=s["commission"],
    )
    reserve(c, b, d.starts, d.minutes)
    transition(c, b, b["status"])
    return b


def ledger(c, b, event, **kw):
    insert(
        c, "wallet_transactions", tutor=b["tutor"], booking=b["id"], event=event, **kw
    )


def settle(c, b):
    cut = pct(b["total"], b["commission"])
    ledger(c, b, "Credit", available=b["total"] - cut, commission=cut)
    transition(c, b, "Completed", total=b["total"])


def balance(c, t):
    get(c, "tutor_applications", t)
    w = one(c, "select * from wallets where tutor=:t", t=t)
    return w["available"] if w else 0


def evidence(c, i, u, kind="evidence"):
    if i:
        f = get(c, "files", i, False)
        need(f["owner"] == u["id"] and f["kind"] == kind)
    return i


class Receipt(BaseModel):
    method: Literal["bkash", "nagad"]
    sender: str = Field(pattern="^01[3-9][0-9]{8}$")
    reference: str = Field(pattern="^[A-Za-z0-9]{5,48}$")
    amount: int = Field(gt=0, strict=True)
    evidence: UUID | None = None


@router.post("/bookings/{i}/payments")
def pay(i: int, d: Receipt, c=DB, u=User):
    b = get(c, "bookings", i)
    first = b["status"] == "Awaiting advance"
    need(b["student"] == u["id"] and (first or b["status"] == "Awaiting final"))
    need(not first or b["expires"] > now(), "Reservation expired", 409)
    s = settings(c)
    need(s[d.method], "Collection method unavailable", 422)
    need(
        d.amount == (b["advance"] if first else b["total"] - b["advance"]),
        "Incorrect amount",
        422,
    )
    stage = "Advance" if first else "Final"
    evidence(c, d.evidence, u)
    insert(
        c,
        "payments",
        booking=i,
        stage=stage,
        **(d.model_dump() | {"reference": d.reference.upper()}),
    )
    transition(
        c,
        b,
        stage + " verification",
        expires=now() + timedelta(minutes=s["verification"]),
    )
    return {"ok": True}


class Decision(BaseModel):
    action: str
    note: str = Field(default="", max_length=3000)
    minutes: int = Field(default=0, ge=0, le=1440)
    starts: AwareDatetime | None = None
    evidence: UUID | None = None
    reference: str = Field(default="", pattern="^([A-Za-z0-9]{5,48})?$")


@router.post("/payments/{i}")
def verify(i: int, d: Decision, c=DB, u=Admin):
    p = get(c, "payments", i)
    b = get(c, "bookings", p["booking"])
    need(
        p["status"] == "Pending"
        and b["status"] == p["stage"] + " verification"
        and d.action in ["Verify", "Reject"],
        "Payment not pending",
        409,
    )
    ok = d.action == "Verify"
    update(c, "payments", i, status="Verified" if ok else "Rejected", note=d.note)
    audit(c, u["id"], d.action + " payment", i)
    first = p["stage"] == "Advance"
    if not ok:
        transition(c, b, "Cancelled" if first else "Awaiting final")
    else:
        ledger(c, b, p["stage"], cash=p["amount"])
        if first:
            transition(c, b, "Confirmed")
        else:
            settle(c, b)
    return {"ok": True}


def dispute(c, b, u, reason, file=None):
    r = insert(c, "disputes", booking=b["id"], prior=b["status"], reason=reason)
    if b["status"] == "Completed":
        amount = b["total"] - pct(b["total"], b["commission"])
        need(
            balance(c, b["tutor"]) >= amount,
            "Funds already committed. Contact support",
            409,
        )
        ledger(c, b, "Freeze-" + str(r["id"]), available=-amount, reserved=amount)
    insert(
        c,
        "dispute_messages",
        dispute=r["id"],
        author=u["id"],
        message=reason,
        evidence=evidence(c, file, u),
    )
    transition(c, b, "Disputed")


@router.post("/bookings/{i}")
def session(i: int, d: Decision, c=DB, u=User):
    b = get(c, "bookings", i)
    student = u["id"] == b["student"]
    tutor = u["id"] == b["tutor"]
    need(student or tutor or u["admin"])
    a, s = d.action, b["status"]
    if a == "Cancel" and s == "Awaiting advance":
        transition(c, b, "Cancelled")
    elif a == "Meeting" and tutor and s in ("Confirmed", "Scheduled"):
        url = urlsplit(d.note)
        need(
            url.scheme == "https"
            and (
                url.hostname in ("meet.google.com", "zoom.us")
                or (url.hostname or "").endswith(".zoom.us")
            )
            and not url.username
            and "\\" not in d.note,
            "Use Google Meet or Zoom",
            422,
        )
        transition(c, b, "Scheduled", meeting=d.note)
    elif (
        a == "Start"
        and tutor
        and s == "Scheduled"
        and now() >= b["starts"] - timedelta(minutes=15)
    ):
        transition(c, b, "In progress")
    elif a == "Finish" and tutor and s == "In progress" and d.minutes:
        transition(c, b, "Confirm duration", actual=d.minutes)
    elif (
        a == "Confirm"
        and student
        and s == "Confirm duration"
        and d.minutes == b["actual"]
    ):
        b["total"] = fee(b["rate"], b["actual"])
        update(c, "bookings", i, total=b["total"])
        if b["total"] > b["advance"]:
            transition(c, b, "Awaiting final")
        elif b["total"] == b["advance"]:
            settle(c, b)
        else:
            b["status"] = "Overpaid"
            dispute(c, b, u, "Return excess advance")
    elif (
        a == "Reschedule"
        and d.starts
        and s in ("Confirmed", "Scheduled")
        and not u["admin"]
    ):
        transition(c, b, "Rescheduling", proposal=d.starts, proposer=u["id"])
    elif (
        a in ("Accept", "Decline") and s == "Rescheduling" and u["id"] != b["proposer"]
    ):
        start = b["proposal"] if a == "Accept" else b["starts"]
        delta = b["ends"] - b["starts"]
        if a == "Accept":
            reserve(c, b, start, delta // timedelta(minutes=1))
        transition(
            c,
            b,
            "Scheduled" if b["meeting"] else "Confirmed",
            starts=start,
            ends=start + delta,
            proposal=None,
        )
    elif (
        a == "Dispute"
        and d.note.strip()
        and s
        in (
            "Confirmed",
            "Scheduled",
            "Rescheduling",
            "In progress",
            "Confirm duration",
            "Awaiting final",
            "Completed",
        )
    ):
        dispute(c, b, u, d.note, d.evidence)
    else:
        need(False, "Invalid action or session time", 409)
    return {"ok": True}


@router.post("/disputes/{i}")
def resolve(i: int, d: Decision, c=DB, u=User):
    r = get(c, "disputes", i)
    b = get(c, "bookings", r["booking"])
    need(
        r["status"] == "Open"
        and (u["admin"] or u["id"] in (b["student"], b["tutor"]))
        and d.note.strip()
    )
    insert(
        c,
        "dispute_messages",
        dispute=i,
        author=u["id"],
        message=d.note,
        evidence=evidence(c, d.evidence, u),
    )
    if d.action == "Reply":
        for who in [b["student"], b["tutor"]]:
            notify(c, who, "Dispute updated")
        return {"ok": True}
    prior = r["prior"]
    refund = d.action == "Refund"
    need(
        u["admin"]
        and (refund and d.reference or d.action == "Resolve" and prior != "Overpaid")
    )
    if prior == "Completed":
        cut = pct(b["total"], b["commission"])
        net = b["total"] - cut
        ledger(
            c,
            b,
            "Release-" + str(i),
            reserved=-net,
            available=0 if refund else net,
            commission=-cut if refund else 0,
        )
    if refund:
        amount = (
            b["total"]
            if prior == "Completed"
            else b["advance"] - (b["total"] if prior == "Overpaid" else 0)
        )
        insert(
            c, "refunds", booking=b["id"], amount=amount, reference=d.reference.upper()
        )
        ledger(c, b, "Refund", cash=-amount)
        if prior == "Overpaid":
            settle(c, b)
        else:
            transition(c, b, "Refunded")
    else:
        transition(c, b, prior)
    update(c, "disputes", i, status=d.action)
    audit(c, u["id"], d.action, i)
    return {"ok": True}


class Withdrawal(BaseModel):
    amount: int = Field(strict=True, gt=0, le=100000000)
    request_key: UUID


@router.post("/withdrawals")
def withdraw(d: Withdrawal, c=DB, t=Tutor):
    amount = d.amount
    locked = get(c, "tutor_applications", t["id"])
    need(
        settings(c)["minimum"] * 100 <= amount <= balance(c, t["id"]),
        "Check minimum and available balance",
        409,
    )
    w = insert(
        c,
        "withdrawal_requests",
        tutor=t["id"],
        method=locked["method"],
        account=locked["account"],
        **d.model_dump(),
    )
    insert(
        c,
        "wallet_transactions",
        tutor=t["id"],
        withdrawal=w["id"],
        event="Reserve",
        available=-amount,
        reserved=amount,
    )
    return w


@router.post("/withdrawals/{i}")
def payout(i: int, d: Decision, c=DB, u=User):
    w = get(c, "withdrawal_requests", i)
    a = d.action
    need(u["admin"] or (a == "Cancelled" and u["id"] == w["tutor"]))
    need(
        a
        in {
            "Pending": ["Approved", "Rejected", "Cancelled"],
            "Approved": ["Processing", "Failed"],
            "Processing": ["Completed", "Failed"],
        }.get(w["status"], []),
        "Invalid payout state",
        409,
    )
    paid = a == "Completed"
    need(not paid or d.reference, "Record the payout reference", 422)
    get(c, "tutor_applications", w["tutor"])
    if a not in ("Approved", "Processing"):
        n = w["amount"]
        insert(
            c,
            "wallet_transactions",
            tutor=w["tutor"],
            withdrawal=i,
            event="Payout" if paid else "Release",
            available=0 if paid else n,
            reserved=-n,
            cash=-n if paid else 0,
        )
    update(
        c,
        "withdrawal_requests",
        i,
        status=a,
        reference=d.reference.upper() if paid else None,
    )
    audit(c, u["id"], "Withdrawal " + a, i)
    notify(c, w["tutor"], "Withdrawal " + a)
    return {"ok": True}
