# InstantTutor

A Bangladesh tutoring marketplace. Students book time or post academic questions. Approved tutors publish availability and earn after manual receipt verification. **Development build. Keep real payments and personal documents out of this environment.**

## Run locally

Use Docker Compose v2 with a local-only database. Run from the repository root.

```sh
cp .env.example .env
# Set POSTGRES_PASSWORD in .env to a fresh, URL-safe random value.
docker compose up --build -d
docker compose ps
```

Open [the marketplace](http://localhost:3000), [administrator sign-in](http://localhost:3000/admin) or [Swagger](http://localhost:8000/docs). Use localhost consistently for origin checks. The API runs migrations at local startup. The named volumes preserve data. Stop with `docker compose down` without the volume removal option.

### Initialize a new local administrator

The local session used during development already has the requested temporary account. A fresh database requires this once. Use a private terminal. The initializer refuses to replace an existing administrator.

```bash
read -rp 'Administrator login ' ADMIN_LOGIN
read -rsp 'Temporary password ' ADMIN_TEMP
export ADMIN_LOGIN ADMIN_TEMP
docker compose exec -e ADMIN_LOGIN -e ADMIN_TEMP api python security.py
unset ADMIN_TEMP ADMIN_LOGIN
```

Sign in at /admin, replace the temporary password and log in again. Change password invalidates all sessions. Nonlocal initialization requires an email login, a new random password of at least 16 characters and ADMIN_TOTP supplied by a secret manager. Enroll the matching Base32 secret in an authenticator before initialization.

### Native installation

Use Python 3.12, Node 24, pnpm 11.25 and PostgreSQL 16. Create separate empty databases for local and test use. Export DATABASE_URL with the postgresql+psycopg driver, e.g. postgresql+psycopg://localhost/instant. Do not commit credentials. In backend create and activate a virtual environment, then run these commands. Run the worker and frontend in separate shells.

```sh
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --host 127.0.0.1
# Second backend shell with the same environment
python worker.py
# Third shell from frontend
pnpm install --frozen-lockfile
pnpm build
pnpm start -H 127.0.0.1
```

### Try each role

1. Register with synthetic details. In local mode without SMTP the verification link appears on screen. Open it, verify and log in. This development convenience makes local mode unsuitable for hosting.
2. Open Become a tutor. Submit a synthetic profile image, test ID image, qualifications, subjects and payout details. Use a second browser profile for the administrator. Review the application and approve it with a note.
3. In Availability, create a future window on a half-hour boundary. Add weekly repeats if needed. Use a different student account to search for the tutor or post a problem. Tutors should publish a matching availability window before offering a time.
4. Book a lesson. For isolated testing only, configure a synthetic collection number in Settings. Never send funds in development. Submit a test reference. In Payments the administrator verifies it. In a live system staff must independently confirm the receipt with the provider.
5. The tutor posts a Meet or Zoom link, starts class within 15 minutes of the scheduled start or later, and submits actual minutes. The student confirms or disputes them. Verify any final receipt before reviewing, withdrawing or processing payouts.
6. Branding accepts PNG, WebP or JPEG assets. Publish the display name, colors and assets, or restore an earlier version. Other open pages poll for updates every 30 seconds.

See [status](PROGRESS.md), [test evidence](TESTING.md), [deployment](DEPLOYMENT.md), [security](SECURITY.md), [architecture](ARCHITECTURE.md), [schema](DATABASE.md), [API](API.md), [maintenance](MAINTENANCE.md) and the [release checklist](PRODUCTION_CHECKLIST.md).
