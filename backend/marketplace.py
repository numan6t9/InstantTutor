import io
import os
import uuid
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Response, UploadFile
from PIL import Image
from pydantic import AwareDatetime, BaseModel, Field

from db import audit, dump, get, insert, need, notify, now, one, rows, run, update
from finance import Decision, evidence
from security import DB, Admin, Tutor, User, matches, remote

router = APIRouter()


def storage(key, data=None):
    if os.getenv("S3_BUCKET"):
        import boto3

        s = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT"])
        args = dict(Bucket=os.environ["S3_BUCKET"], Key=str(key))
        if data:
            return s.put_object(**args, Body=data)
        return s.get_object(**args)["Body"].read()
    need(not remote, "Object storage required", 503)
    p = Path("storage") / str(key)
    p.parent.mkdir(exist_ok=True, mode=0o700)
    if data:
        return p.write_bytes(data)
    return p.read_bytes()


@router.post("/files/{kind}")
def upload(
    kind: Literal["document", "photo", "evidence", "brand", "problem"],
    file: UploadFile,
    u=User,
    c=DB,
):
    need(kind != "brand" or u["admin"])
    raw = file.file.read(5000001)
    need(len(raw) <= 5000000, "Maximum file size is 5 MB", 413)
    try:
        im = Image.open(io.BytesIO(raw), formats=["JPEG", "PNG", "WEBP"])
        need(im.width * im.height <= 12000000, "Image too large", 413)
        im.thumbnail((1800, 1800))
        out = io.BytesIO()
        im.convert("RGBA").save(out, "WEBP", quality=89)
    except Exception:
        need(False, "Choose a valid JPG, PNG or WebP image", 422)
    key = uuid.uuid4()
    storage(key, out.getvalue())
    insert(c, "files", id=key, kind=kind, owner=u["id"])
    return str(key)


@router.get("/public/{key}")
def public(key: uuid.UUID, c=DB):
    need(
        one(
            c,
            "select id from tutor_applications t join users using(id) where photo=:k and status='Approved' and not disabled",
            k=key,
        )
        or one(
            c,
            "select id from branding_versions where data->>'logo'=:k or data->>'icon'=:k or data->>'dark'=:k",
            k=str(key),
        )
    )
    return Response(storage(key), media_type="image/webp")


@router.get("/files/{key}")
def private(key: uuid.UUID, u=User, c=DB):
    f = get(c, "files", key, False)
    need(
        u["admin"]
        or (f["kind"] != "document" and f["owner"] == u["id"])
        or (
            f["kind"] == "problem"
            and one(
                c,
                "select id from tutor_applications where id=:i and status='Approved'",
                i=u["id"],
            )
            and one(
                c,
                "select id from problem_posts where attachment=:k and status='Open'",
                k=key,
            )
        )
    )
    return Response(storage(key), media_type="image/webp")


Short = Annotated[str, Field(min_length=1, max_length=300, pattern=r"\S")]
Phone = Annotated[str, Field(pattern="^01[3-9][0-9]{8}$")]


class Profile(BaseModel):
    department: Short
    year: Short
    qualifications: Short
    subjects: Short
    topics: Short
    bio: Short
    language: Short
    level: Short


class Application(Profile):
    student_id: Short
    institutional_email: str = ""
    method: Literal["bkash", "nagad"]
    account: Phone
    rate: int = Field(ge=100, le=10000000)
    photo: uuid.UUID
    document: uuid.UUID


@router.post("/apply")
def apply(d: Application, u=User, c=DB):
    need(not u["admin"])
    old = one(c, "select * from tutor_applications where id=:i for update", i=u["id"])
    need(not old or old["status"] in ("Rejected", "Resubmit"))
    evidence(c, d.photo, u, "photo")
    evidence(c, d.document, u, "document")
    data = dict(
        details=dump(
            d.model_dump(exclude={"photo", "document", "method", "account", "rate"})
        ),
        photo=d.photo,
        document=d.document,
        method=d.method,
        account=d.account,
        rate=d.rate,
        status="Pending",
        reason=None,
    )
    if old:
        update(c, "tutor_applications", u["id"], **data)
    else:
        insert(c, "tutor_applications", id=u["id"], **data)
    return {"ok": True}


class Edit(BaseModel):
    rate: int = Field(ge=100, le=10000000)
    subjects: Short
    topics: Short
    language: Short
    bio: Short
    paused: bool = False
    photo: uuid.UUID | None = None


@router.post("/profile")
def edit(d: Edit, t=Tutor, u=User, c=DB):
    evidence(c, d.photo, u, "photo")
    update(
        c,
        "tutor_applications",
        t["id"],
        rate=d.rate,
        photo=d.photo or t["photo"],
        paused=d.paused,
        details=dump(t["details"] | d.model_dump(exclude={"rate", "photo", "paused"})),
    )
    return {"ok": True}


class Destination(BaseModel):
    method: Literal["bkash", "nagad"]
    account: Phone
    password: str


@router.post("/destination")
def destination(d: Destination, t=Tutor, u=User, c=DB):
    need(matches(u, d.password))
    update(c, "tutor_applications", t["id"], method=d.method, account=d.account)
    audit(c, t["id"], "Change payout destination", t["id"])
    return {"ok": True}


@router.post("/applications/{i}")
def approve(i: int, d: Decision, c=DB, u=Admin):
    get(c, "tutor_applications", i)
    need(
        d.action in ["Approved", "Rejected", "Resubmit", "Under review", "Suspended"]
        and (d.note.strip() or d.action in ("Approved", "Under review"))
    )
    update(c, "tutor_applications", i, status=d.action, reason=d.note)
    notify(c, i, "Application " + d.action + " " + d.note)
    audit(c, u["id"], "Tutor " + d.action, i)
    return {"ok": True}


class Slot(BaseModel):
    starts: AwareDatetime
    ends: AwareDatetime
    weeks: int = Field(default=1, ge=1, le=52)


@router.post("/slots")
def slot(d: Slot, t=Tutor, c=DB):
    from datetime import timedelta

    need(
        now() < d.starts < d.ends <= d.starts + timedelta(hours=24),
        "Invalid time window",
        422,
    )
    get(c, "tutor_applications", t["id"])
    for n in range(d.weeks):
        start, end = d.starts + timedelta(weeks=n), d.ends + timedelta(weeks=n)
        need(
            not one(
                c,
                "select id from tutor_availability where tutor=:t and starts<:e and ends>:s",
                t=t["id"],
                s=start,
                e=end,
            ),
            "Overlapping availability",
            409,
        )
        insert(c, "tutor_availability", tutor=t["id"], starts=start, ends=end)
    return {"ok": True}


@router.post("/slots/{i}/remove")
def remove(i: int, t=Tutor, c=DB):
    need(get(c, "tutor_availability", i)["tutor"] == t["id"])
    run(c, "delete from tutor_availability where id=:i", i=i)
    return {"ok": True}


@router.get("/tutors")
def search(
    q: str = "",
    institution: str = "",
    language: str = "",
    level: str = "",
    subject: str = "",
    topic: str = "",
    minimum: int = 0,
    maximum: int = 10000000,
    rating: int = 0,
    sort: str = "Rating",
    page: int = 1,
    tutor: int = 0,
    at: AwareDatetime | None = None,
    c=DB,
):
    order = {
        "Lowest fee": "rate",
        "Highest fee": "rate desc",
        "Earliest": "soon",
        "Most reviewed": "reviews desc",
        "Completed": "completed desc",
    }.get(sort, "rating desc")
    result = rows(
        c,
        f"""select u.id,u.name,u.institution,t.rate,t.photo,t.details-'student_id'-'institutional_email' details,
 r.*,a.soon from tutor_applications t join users u using(id)
 cross join lateral (select count(*) completed,count(v.overall) reviews,round(avg(v.overall),2) rating from bookings b left join reviews v on v.booking=b.id and not v.hidden where b.tutor=t.id and b.status='Completed') r
 cross join lateral (select min(starts) soon from tutor_availability where tutor=t.id and ends>now()) a
 where not u.disabled and t.status='Approved' and not t.paused and (:id=0 or u.id=:id)
 and concat_ws(' ',u.name,institution,t.details->>'subjects',t.details->>'topics',t.details->>'department') ilike :q
 and institution ilike :inst and t.details->>'language' ilike :lang and t.details->>'level' ilike :level and t.details->>'subjects' ilike :subject and t.details->>'topics' ilike :topic
 and rate between :lo and :hi and coalesce(rating,0)>=:rating and (cast(:at as timestamptz) is null or exists(select 1 from tutor_availability where tutor=t.id and starts<=:at and ends>:at and not exists(select 1 from reservations where tutor=t.id and instant=:at)))
 order by {order} nulls last,u.id limit 12 offset :offset""",
        id=tutor,
        q=f"%{q}%",
        inst=f"%{institution}%",
        lang=f"%{language}%",
        level=f"%{level}%",
        subject=f"%{subject}%",
        topic=f"%{topic}%",
        lo=minimum,
        hi=maximum,
        rating=rating,
        at=at,
        offset=max(0, page - 1) * 12,
    )
    for x in result:
        x["slots"] = rows(
            c,
            "select starts,ends from tutor_availability where tutor=:i and ends>now() order by starts",
            i=x["id"],
        )
        x["busy"] = [
            v["instant"]
            for v in rows(
                c, "select instant from reservations where tutor=:i", i=x["id"]
            )
        ]
        x["feedback"] = rows(
            c,
            "select overall,categories,feedback,recommend,response,v.created,b.topic from reviews v join bookings b on b.id=v.booking where not hidden and b.status='Completed' and tutor=:i order by v.created desc",
            i=x["id"],
        )
    return result


class Problem(BaseModel):
    title: Short
    subject: Short
    topic: Short
    description: Short
    level: Short
    language: Short
    starts: AwareDatetime
    minutes: int = Field(ge=30, le=720, multiple_of=30)
    budget: int = Field(gt=0, le=10000000)
    attachment: uuid.UUID | None = None


@router.post("/problems")
def post(d: Problem, u=User, c=DB):
    need(not u["admin"] and d.starts > now())
    evidence(c, d.attachment, u, "problem")
    return insert(
        c,
        "problem_posts",
        student=u["id"],
        title=d.title,
        details=dump(
            d.model_dump(
                include={"subject", "topic", "level", "language", "description"}
            )
        ),
        minutes=d.minutes,
        starts=d.starts,
        budget=d.budget,
        attachment=d.attachment,
    )


class Offer(BaseModel):
    rate: int = Field(ge=100, le=10000000)
    starts: AwareDatetime
    message: Short


@router.post("/problems/{i}")
def offer(i: int, d: Offer, t=Tutor, c=DB):
    p = get(c, "problem_posts", i)
    need(p["student"] != t["id"] and p["status"] == "Open" and d.starts > now())
    notify(c, p["student"], "New tutor interest · " + p["title"])
    return insert(c, "tutor_interests", problem=i, tutor=t["id"], **d.model_dump())


@router.post("/interests/{i}/remove")
def retract(i: int, t=Tutor, c=DB):
    a = get(c, "tutor_interests", i)
    need(
        t["id"] == a["tutor"]
        and get(c, "problem_posts", a["problem"])["status"] == "Open"
    )
    run(c, "delete from tutor_interests where id=:i", i=i)
    return {"ok": True}


Star = Annotated[int, Field(ge=1, le=5)]


class Review(BaseModel):
    overall: Star
    knowledge: Star
    teaching: Star
    communication: Star
    punctuality: Star
    solving: Star
    value: Star
    feedback: Short
    recommend: bool


@router.post("/reviews/{i}")
def review(i: int, d: Review, u=User, c=DB):
    b = get(c, "bookings", i)
    need(b["student"] == u["id"] and b["status"] == "Completed")
    run(
        c,
        """insert into reviews(booking,overall,categories,feedback,recommend) values(:i,:o,:cat,:f,:r) on conflict(booking) do update set overall=:o,categories=:cat,feedback=:f,recommend=:r""",
        i=i,
        o=d.overall,
        cat=dump(d.model_dump(exclude={"overall", "feedback", "recommend"})),
        f=d.feedback,
        r=d.recommend,
    )
    notify(c, b["tutor"], "New or updated review")
    return {"ok": True}


@router.post("/reviews/{i}/action")
def react(i: int, d: Decision, u=User, c=DB):
    b = get(c, "bookings", i)
    if u["admin"] and d.action in ("Hide", "Restore"):
        run(
            c,
            "update reviews set hidden=:h where booking=:i",
            h=d.action == "Hide",
            i=i,
        )
        audit(c, u["id"], d.action + " review", i)
    else:
        need(
            d.note.strip()
            and b["tutor"] == u["id"]
            and d.action in ("Report", "Respond")
        )
        field = "reported" if d.action == "Report" else "response"
        run(c, f"update reviews set {field}=:note where booking=:i", note=d.note, i=i)
    return {"ok": True}
