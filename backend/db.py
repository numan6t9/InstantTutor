import json
import os
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import create_engine, text

engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, pool_timeout=8)


def now():
    return datetime.now(UTC)


def run(c, sql, **kw):
    return c.execute(text(sql), kw)


def rows(c, sql, **kw):
    return [dict(x) for x in run(c, sql, **kw).mappings()]


def one(c, sql, **kw):
    return next(iter(rows(c, sql, **kw)), None)


def need(ok, message="Access denied", code=403):
    if not ok:
        raise HTTPException(code, message)


def get(c, table, key, lock=True):
    r = one(
        c, f"select * from {table} where id=:k" + (" for update" if lock else ""), k=key
    )
    need(r, "Record not found", 404)
    return r


def insert(c, table, **kw):
    keys = ",".join(kw)
    values = ",".join(":" + k for k in kw)
    return one(c, f"insert into {table} ({keys}) values ({values}) returning *", **kw)


def update(c, table, key, **kw):
    fields = ",".join(f"{k}=:{k}" for k in kw)
    run(c, f"update {table} set {fields} where id=:key", key=key, **kw)


def audit(c, u, event, target):
    insert(c, "admin_audit_logs", actor=u, action=event, target=str(target))


def notify(c, owner, message):
    insert(c, "notifications", owner=owner, message=message)


def settings(c):
    return get(c, "platform_settings", 1, False)["data"]


def dump(x):
    return json.dumps(x, ensure_ascii=False)
