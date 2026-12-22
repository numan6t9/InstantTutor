# Operating guide

Daily, compare verified receipts, refunds, payouts and the ledger with independent provider statements. Review overdue verification notifications and failed email jobs. Investigate nonzero reconciliation variances and negative balances before further payouts. Treat processing withdrawals as potentially sent until confirmed. Do not blindly retry a transfer.

Back up PostgreSQL daily with encrypted, access-controlled retention. Back up objects separately and preserve a manifest with checksums. For a local drill use pg_dump -Fc against the source, then pg_restore --exit-on-error into a newly created isolated database. Compare revision, record counts, wallet sums and a sample of authorized file reads. Exercise recovery monthly. Never restore over a live database.

Weekly, review dependency advisories, build locks and update in a feature branch. Run migrations, tests, type checks, browser checks and scans before merging. Patch urgent vulnerabilities promptly. Review permissions monthly. Monitor API error rate, response time, DB locks, pool saturation, worker health and storage. Paginate the dashboards and benchmark discovery before scaling replicas. Move limits to shared infrastructure before horizontal scaling.

For incidents, stop affected writes, preserve logs without credentials, revoke compromised sessions, rotate affected secrets, notify the responsible owner and determine legal notification duties. Reconcile provider activity before restoring service. Document the cause and add regression coverage.

For 403 errors check ORIGIN, HTTPS and account approval. For missing tables check the database, search_path and revision. For absent mail check the SMTP sender and worker. Missing time slots may be reserved or in the past. Check Asia/Dhaka time. For build configuration errors use the locked dependencies and compiler API setting.
