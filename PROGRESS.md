# InstantTutor status · 22 December 2026

**Phase 14 testing and partial phase 15 infrastructure. Production remains closed.**

## Implemented locally

Next.js and FastAPI with PostgreSQL persistence, registration, role checks, administrator rotation, tutor approval and private images, searchable profiles, weekly availability, direct and problem-based reservations, manual payment decisions, meeting links, confirmed duration, reviews and replies, append-only earnings and payout reservations, disputes and refunds, branding, settings, alerts, reports and a worker. The administrator dashboard and student and tutor views share one application.

## Tested

Seven PostgreSQL tests, six image tests, a Chromium journey, TypeScript, optimized build, selected lint checks and a local database restoration passed. See TESTING.md for scope and warnings. No independent verification.

## Infrastructure

Supabase staging in Mumbai is on the approved free tier. The private schema is at 002. No production data or cloud application login has been added. API, worker and web run locally. The founder authorized a sanitized public snapshot in numan6t9/InstantTutor. Check the remote branch and CI status before deployment. Docker was unavailable locally. No paid service was activated.

## Remaining engineering and release work

1. Verify GitHub publication, CI execution and container verification. Configure the dedicated database login, S3 bucket, SMTP, staging host and monitoring using protected secrets. See DEPLOYMENT.md.
2. Complete full Bangla localization, reusable UI components, calendar exceptions, catalog administration, editable verified identity workflow, admin username and MFA enrollment controls, PDF scanning, safe SVG support, dark logo rendering and support escalation. Current profiles use JSON for offerings and identity. Normalize and migrate them before scaling.
3. Improve dashboard pagination, review moderation workflow, analytics and alerts. Pending payment verification creates a staff reminder rather than automatic rejection. Full refunds and excess-advance refunds are implemented. General partial refunds and post-withdrawal recovery need controlled adjustment handling. No collection numbers are enabled by default.
4. Finish browser journeys, component and accessibility tests, email failure recovery, distributed limits, security review, production-scale restore, staging benchmarks and provider reconciliation. No capacity claim is supported.
5. Obtain explicit founder approval for any spending and production release, plus independent legal and provider reviews. Keep registration and real transfers closed to the public until these gates pass.
