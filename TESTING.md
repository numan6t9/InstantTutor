# Verification record · 22 December 2026

| Check | Observed result |
|---|---|
| Local PostgreSQL 16.2 migrations | Fresh development and test databases upgraded through 002 |
| Pytest with PostgreSQL | 13 passed in 8.74 s on the last full run. One Starlette warning about the httpx test client |
| Finance | Concurrent competing reservations and withdrawals, duplicate reference, duplicate approvals, payout replay, 30/15/85 calculation, short-session refund, repeated dispute freeze and release, rejected withdrawal |
| Identity and access | Email link replay, first-login rotation, old password invalidation, account suspension, private document denial, unapproved tutor exclusion, unauthorized brand write, invalid image and expired session |
| Marketplace | Search, availability, direct booking, interest selection, duplicate interest, review, manual receipt and dispute transitions |
| Worker | Expiration and simulated delivery failure with retry scheduling |
| Chromium | 1366 and 390 px width checks, search, registration, verification, login, reload, logout, admin route. Screenshots inspected. Passed after switching from network-idle to a visible content check |
| Build | Next.js optimized webpack build and TypeScript passed using the compiler API. Ruff E9 and F passed |
| Restore | Local custom-format pg_dump of synthetic test DB restored into isolated PostgreSQL. Initial restore returned three users. Cloud recovery remains untested |
| Cloud | Revision 002, 29 tables/views including version metadata, zero users, anonymous and authenticated schema usage denied, app ledger update denied. Supabase security advisor returned no lints |

### Repeat

Use a dedicated disposable test database ending in _test. The integration fixtures truncate its application records. In backend, install requirements and run alembic upgrade head then pytest -q. For browser checks install Playwright and its Chromium headless shell. Run python browser_check.py against an empty local marketplace with both services running. It creates a synthetic account. Run pnpm build and pnpm check in frontend. Run python export_docs.py against a migrated database to regenerate API and schema references.

The API test uses a controlled database time adjustment to start a future session. No live money, video attendance, SMTP receipt, cloud storage, production traffic or independent audit was simulated as a success. Remaining tests include all browser role journeys, accessibility, load, SMTP delivery, network disruption, hosted rollback, cloud storage permissions and full CI.
The initial GitHub Actions browser check incorrectly assumed an empty directory after database fixtures ran. The updated test accepts both populated and empty initial results, then checks a specific search. The combined static export and FastAPI build passed the Chromium flow locally with a populated test database.

The second GitHub run passed Chromium and flagged Pillow 13.0.0 in pip-audit. The upload pipeline now uses explicit libvips raster decoders, dimensions and byte limits, and metadata-free WebP output. Six local tests exercise the three formats, malformed content and size limits. The local production frontend dependency audit returned no known vulnerabilities.

## Final verification for application commit 6663651

[GitHub Actions](https://github.com/numan6t9/InstantTutor/actions/runs/51095222165) passed migrations, Pytest, Ruff, frontend checks, browser smoke tests, pip-audit, pnpm audit and Gitleaks. The separate staging job was skipped. A local three-role Chromium check against the combined export and an isolated test database verified booking, synthetic receipt submission, wallet display, administrator receipt approval and the reconciliation screen. A revision 002 restore matched three users, one booking, two file records, seven notifications and the zero net available plus reserved balance of the source fixture. This check covered metadata only for uploaded files.
