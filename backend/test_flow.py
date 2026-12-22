import io
import secrets
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from db import engine, insert, now, one, run
from finance import fee, pct
from main import app, limits
from security import origin, ph

assert engine.url.database.endswith("_test")


def client():
    return TestClient(
        app, base_url=origin, headers={"Origin": origin, "X-Instant": "1"}
    )


def post(c, path, status=200, **data):
    r = c.post("/api/v1/" + path, json=data)
    assert r.status_code == status, (path, r.text)
    return r.json()


def dash(c):
    return c.get("/api/v1/dashboard").json()


def image(c, kind):
    b = io.BytesIO()
    Image.new("RGB", (10, 10)).save(b, "PNG")
    r = c.post("/api/v1/files/" + kind, files={"file": ("a.png", b.getvalue())})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def accounts():
    limits.clear()
    with engine.begin() as c:
        run(
            c,
            "truncate users,branding_versions,transfer_references restart identity cascade",
        )
        insert(c, "branding_versions", data='{"name":"Test"}')
        run(
            c,
            """update platform_settings set data=jsonb_set(data,'{bkash}','"01700000001"')""",
        )
        pw = secrets.token_urlsafe(18)
        insert(
            c,
            "users",
            name="Admin",
            email="admin",
            password=ph.hash(pw),
            verified=True,
            rotate=True,
            admin=True,
        )
    a, s, t = client(), client(), client()
    post(a, "login", email="admin", password=pw, role="Admin")
    assert a.get("/api/v1/dashboard").status_code == 403
    new = secrets.token_urlsafe(16)
    post(a, "password", password=pw, new=new, confirm=new)
    post(a, "login", 401, email="admin", password=pw, role="Admin")
    post(a, "login", email="admin", password=new, role="Admin")
    for n, x in enumerate((s, t)):
        cred = dict(email=f"user{n}@example.org", password=pw)
        token = post(
            x,
            "register",
            **cred,
            name="Test User",
            institution="School",
            phone=f"0170000000{n}",
            confirm=pw,
        )["localLink"].split("=")[-1]
        post(x, "redeem", token=token)
        post(x, "redeem", 400, token=token)
        post(x, "login", **cred)
    doc = image(t, "document")
    post(
        t,
        "apply",
        department="CS",
        year="2",
        qualifications="BSc",
        subjects="Algorithms",
        topics="Binary Search",
        bio="Test",
        language="Bangla",
        level="College",
        student_id="123",
        method="bkash",
        account="01700000000",
        rate=50000,
        photo=image(t, "photo"),
        document=doc,
    )
    assert s.get("/api/v1/files/" + doc).status_code == 403
    assert a.get("/api/v1/files/" + doc).status_code == 200
    assert not s.get("/api/v1/tutors").json()
    post(a, "applications/3", action="Approved")
    assert s.get("/api/v1/tutors?q=binary").json()[0]["name"] == "Test User"
    start = now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=2)
    post(
        t,
        "slots",
        starts=start.isoformat(),
        ends=(start + timedelta(hours=4)).isoformat(),
    )
    return (
        a,
        s,
        t,
        dict(
            tutor=3,
            subject="Algorithms",
            topic="Binary Search",
            description="Help",
            starts=start.isoformat(),
            minutes=120,
            rate=50000,
        ),
    )


def advance(a, s, i):
    data = dict(sender="01700000001", method="bkash", amount=30000, reference="PAY0001")
    path = f"bookings/{i}/payments"
    post(s, path, 422, **(data | {"amount": -1}))
    post(s, path, **data)
    post(s, "payments/1", 403, action="Verify")
    post(a, "payments/1", action="Verify")
    post(a, "payments/1", 409, action="Verify")


def test_lifecycle(accounts):
    a, s, t, d = accounts
    with ThreadPoolExecutor(2) as pool:
        assert sorted(
            pool.map(lambda _: s.post("/api/v1/bookings", json=d).status_code, range(2))
        ) == [200, 409]
    i = dash(s)["bookings"][0]["id"]
    advance(a, s, i)
    path = f"bookings/{i}"
    post(t, path, action="Meeting", note="https://meet.google.com/test")
    with engine.begin() as c:
        run(c, "update bookings set starts=now() where id=:i", i=i)
    post(t, path, action="Start")
    post(t, path, action="Finish", minutes=120)
    post(s, path, action="Confirm", minutes=120)
    data = dict(method="bkash", sender="01700000001", amount=70000)
    post(s, path + "/payments", 409, reference="pay0001", **data)
    post(s, path + "/payments", reference="PAY0002", **data)
    post(a, "payments/" + str(dash(a)["payments"][0]["id"]), action="Verify")
    w = dash(t)["wallets"][0]
    assert w["available"] == 85000 and w["commission"] == 15000
    post(
        s,
        f"reviews/{i}",
        **dict.fromkeys(
            [
                "overall",
                "teaching",
                "knowledge",
                "communication",
                "punctuality",
                "solving",
                "value",
            ],
            5,
        ),
        feedback="Helpful",
        recommend=True,
    )
    assert s.get("/api/v1/tutors").json()[0]["rating"] == 5
    with ThreadPoolExecutor(2) as pool:
        assert sorted(
            pool.map(
                lambda _: (
                    t.post(
                        "/api/v1/withdrawals",
                        json=dict(amount=60000, request_key=str(uuid.uuid4())),
                    ).status_code
                ),
                range(2),
            )
        ) == [200, 409]
    for state in ["Approved", "Processing", "Completed"]:
        post(a, "withdrawals/1", action=state, reference="PAYOUT1")
    post(a, "withdrawals/1", 409, action="Completed", reference="PAYOUT1")
    assert dash(t)["wallets"][0]["available"] == 25000


def test_problem_refund(accounts):
    a, s, t, d = accounts
    post(
        s,
        "problems",
        title="Help",
        level="School",
        budget=100000,
        language="Bangla",
        **d,
    )
    post(t, "problems/1", message="Introduction", **d)
    post(t, "problems/1", 409, message="Introduction", **d)
    post(s, "bookings", interest=1, **d)
    advance(a, s, 1)
    post(s, "bookings/1", action="Dispute", note="Absent")
    post(a, "disputes/1", action="Refund", reference="RET001", note="Returned")
    assert sum(x["cash"] for x in dash(a)["ledger"]) == 0
    assert dash(s)["bookings"][0]["status"] == "Refunded"


def test_brand_access(accounts):
    a, s, t, d = accounts
    brand = dict(
        name="Brand",
        tagline="New",
        primary="#059669",
        secondary="#0F172A",
        logo=image(a, "brand"),
    )
    post(s, "brand", 403, **brand)
    post(a, "brand", **brand)
    assert client().get("/api/v1/config").json()["brand"]["name"] == "Brand"
    assert (
        s.post(
            "/api/v1/files/photo", files={"file": ("file.png", b"<script>")}
        ).status_code
        == 422
    )
    post(a, "users/2", action="Suspend")
    assert s.get("/api/v1/dashboard").status_code == 401


def test_precision():
    assert fee(50000, 120) == 100000 and pct(100000, 15) == 15000 and pct(5, 30) == 2


def finish(accounts, minutes):
    a, s, t, d = accounts
    post(s, "bookings", **d)
    advance(a, s, 1)
    post(t, "bookings/1", action="Meeting", note="https://meet.google.com/test")
    with engine.begin() as c:
        run(c, "update bookings set starts=now()")
    post(t, "bookings/1", action="Start")
    post(t, "bookings/1", action="Finish", minutes=minutes)
    post(s, "bookings/1", action="Confirm", minutes=minutes)


def test_short_session(accounts):
    a, s, t, d = accounts
    finish(accounts, 24)
    assert not dash(t)["wallets"][0]["available"]
    post(a, "disputes/1", action="Refund", reference="BACK01", note="Refund excess")
    w = dash(t)["wallets"][0]
    assert w["available"] == 17000 and w["commission"] == 3000
    assert sum(r["cash"] for r in dash(a)["ledger"]) == 20000


def test_repeated_dispute(accounts):
    a, s, t, d = accounts
    finish(accounts, 36)
    for i in [1, 2]:
        post(s, "bookings/1", action="Dispute", note="Review")
        assert dash(t)["wallets"][0]["available"] == 0
        post(a, f"disputes/{i}", action="Resolve", note="Resolved")
        assert dash(t)["wallets"][0]["available"] == 25500
    post(t, "withdrawals", amount=20000, request_key=str(uuid.uuid4()))
    post(a, "withdrawals/1", action="Rejected")
    assert dash(t)["wallets"][0]["available"] == 25500


def test_expiry_retry(accounts, monkeypatch):
    import worker

    a, s, t, d = accounts
    post(s, "bookings", **d)

    def fail(*args):
        raise TimeoutError

    monkeypatch.setattr(worker, "send", fail)
    with engine.begin() as c:
        run(c, "update bookings set expires=now()-interval '1 hour'")
        worker.tick(c)
        assert worker.deliver(c)
        assert one(c, "select count(*) n from notifications where attempts=1")["n"] == 1
        assert not one(c, "select * from reservations")
        run(c, "update user_sessions set expires=now()-interval '1 hour'")
    assert s.get("/api/v1/dashboard").status_code == 401
