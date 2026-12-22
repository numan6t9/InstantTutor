"""Regenerate API and database references from the currently migrated database."""

from pathlib import Path
import json
from sqlalchemy import inspect
from main import app
from db import engine

root = Path(__file__).resolve().parents[1]
schema = app.openapi()
(root / "openapi.json").write_text(json.dumps(schema, indent=2))
api = [
    "# HTTP API",
    "",
    "Open the API origin at /docs for interactive Swagger documentation. The browser calls /api/v1 through the Next.js origin. Use the session cookie, the exact configured Origin and X-Instant header equal to 1 for writes. Send JSON except for multipart file uploads. Datetimes include an offset. Amounts are integer poisha except the settings minimum in whole taka. Validation errors return 422, authorization errors 401 or 403 and conflicts 409. See openapi.json for request schemas. Some responses are dynamically shaped.",
    "",
    "| Method | Path | Operation |",
    "|---|---|---|",
]
for path, methods in schema["paths"].items():
    for method, d in methods.items():
        api.append(f"| {method.upper()} | `{path}` | {d['summary']} |")
(root / "API.md").write_text("\n".join(api) + "\n")
db = inspect(engine)
erd = [
    "# PostgreSQL schema",
    "",
    "Generated at revision 002. See backend/migrations/versions for exact constraints, triggers and view definitions. Accounts have a default student role. An approved application grants teaching rights. Financial records use integer poisha. The wallets view sums ledger deltas. Tutor identity and offerings use reviewed profile JSON in this implementation.",
    "",
    "```mermaid",
    "erDiagram",
]
for table in db.get_table_names():
    keys = db.get_pk_constraint(table)["constrained_columns"]
    foreign = db.get_foreign_keys(table)
    erd.append(table + " {")
    for col in db.get_columns(table):
        typ = str(col["type"]).split()[0].replace("()", "")
        erd.append(
            "  " + typ + " " + col["name"] + (" PK" if col["name"] in keys else "")
        )
    erd.append("}")
    for fk in foreign:
        k = fk["constrained_columns"][0]
        optional = next(
            col["nullable"] for col in db.get_columns(table) if col["name"] == k
        )
        erd.append(
            fk["referred_table"]
            + (" |o" if optional else " ||")
            + "--"
            + ("o|" if [k] == keys else "o{")
            + " "
            + table
            + " : "
            + k
        )
erd += [
    "```",
    "",
    "Use alembic upgrade head in backend with DATABASE_URL set. Take an encrypted backup before any migration. To roll back, restore into a clean isolated database and switch consumers after reconciliation. Never edit an applied revision.",
]
(root / "DATABASE.md").write_text("\n".join(erd) + "\n")
