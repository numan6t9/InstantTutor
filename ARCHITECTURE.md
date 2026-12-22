# System design

```mermaid
flowchart LR
 Browser --> Next[Next.js and React]
 Next -->|same origin rewrite| API[FastAPI]
 API -->|SQLAlchemy transaction| DB[(PostgreSQL)]
 API -->|authorized image access| Store[Private S3 bucket or local volume]
 Jobs[Python worker] --> DB
 Jobs --> SMTP
 API --> SMTP
 Browser -->|participant link| Class[Meet or Zoom]
 Staff[Administrator] -->|manual verification| API
```

The frontend uses React Hook Form, Zod, Tailwind and TanStack Query. The backend uses SQLAlchemy Core bound parameters, Pydantic and one transaction per API write. db.py centralizes persistence. security.py owns authentication, marketplace.py handles discovery and files, finance.py controls booking and ledger transitions, main.py composes dashboards and settings. worker.py handles expiration, reminders and email retries. Docker and CI live beside these services.

## Booking contract

A booking snapshots the rate in poisha, commission and advance percentage. Half-hour reservations use a composite primary key so inserts for overlapping tutor slots conflict atomically. Offer selection locks the problem and checks its owner. Failed requests roll back. A submitted receipt stays under review until staff decide, with an overdue alert to avoid releasing a paid booking silently.

For 120 minutes at ৳500/hour the estimate is ৳1,000. Advance verification records ৳300 cash. The student confirms the minutes before final collection. A verified ৳700 balance triggers one credit of ৳850 and commission of ৳150. Round to the nearest poisha with ties up. Overpayments enter refund review. A zero balance settles immediately. Withdrawals lock the tutor row, read ledger sums and transfer available funds into reserved funds. Failed requests release reservations. Disputes freeze eligible earnings.

Gateway integration should map verified provider events into the same locked receipt transitions. Keep unique provider references, independent reconciliation and replay tests. Do not let a browser callback confirm a transaction.
