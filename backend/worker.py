"""Run one worker per environment. SMTP delivery is at least once."""

import logging
import os
import time
from datetime import timedelta

from db import engine, notify, now, one, rows, run, update
from finance import expire
from security import origin, send


def tick(c):
    expire(c)
    run(
        c,
        "update problem_posts set status='Expired' where status='Open' and starts<now()",
    )
    for table in ("tokens", "user_sessions"):
        run(c, f"delete from {table} where expires<now()")
    for b in rows(
        c,
        """select * from bookings where
 (status in ('Confirmed','Scheduled') and starts between now() and now()+interval '30 minutes')
 or (status in ('Advance verification','Final verification') and expires<now()) for update skip locked""",
    ):
        late = b["status"].endswith("verification")
        kind = b["status"] if late else "Class reminder"
        if one(
            c,
            "insert into reminders values(:i,:s,:k) on conflict do nothing returning *",
            i=b["id"],
            s=b["starts"],
            k=kind,
        ):
            recipients = (
                [r["id"] for r in rows(c, "select id from users where admin")]
                if late
                else [b["student"], b["tutor"]]
            )
            for i in recipients:
                notify(
                    c,
                    i,
                    f"Booking #{b['id']} · "
                    + (
                        "Payment review overdue"
                        if late
                        else "Class starts within 30 minutes"
                    ),
                )


def deliver(c):
    row = one(
        c,
        """select n.*,u.email from notifications n join users u on u.id=n.owner where not disabled and verified and n.delivered is null and n.next_attempt<=now() and attempts<5 order by n.id limit 1 for update of n skip locked""",
    )
    if not row:
        return False
    brand = one(c, "select data from branding_versions order by id desc limit 1")[
        "data"
    ]
    try:
        send(
            row["email"],
            brand["name"] + " · Account update",
            brand["tagline"]
            + "\nYou have a new notification. Sign in at "
            + origin
            + "/#Notifications",
        )
    except Exception:
        logging.warning("Notification %s delivery failed", row["id"])
        update(
            c,
            "notifications",
            row["id"],
            attempts=row["attempts"] + 1,
            next_attempt=now() + timedelta(minutes=2 ** row["attempts"]),
        )
    else:
        update(c, "notifications", row["id"], delivered=now())
    return True


if __name__ == "__main__":
    while True:
        try:
            with engine.begin() as c:
                tick(c)
            if os.getenv("SMTP_HOST") or os.getenv("RESEND_API_KEY"):
                for _ in range(30):
                    with engine.begin() as c:
                        if not deliver(c):
                            break
        except Exception:
            logging.error("Worker cycle failed")
        time.sleep(30)
