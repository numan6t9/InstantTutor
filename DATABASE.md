# PostgreSQL schema

Generated at revision 002. See backend/migrations/versions for exact constraints, triggers and view definitions. Accounts have a default student role. An approved application grants teaching rights. Financial records use integer poisha. The wallets view sums ledger deltas. Tutor identity and offerings use reviewed profile JSON in this implementation.

```mermaid
erDiagram
alembic_version {
  VARCHAR(32) version_num PK
}
users {
  INTEGER id PK
  TEXT name
  TEXT email
  TEXT phone
  TEXT institution
  TEXT password
  BOOLEAN admin
  BOOLEAN verified
  BOOLEAN rotate
  BOOLEAN disabled
  TEXT mfa
  TIMESTAMP created
}
user_sessions {
  TEXT token PK
  INTEGER owner
  TIMESTAMP expires
}
users |o--o{ user_sessions : owner
tokens {
  TEXT token PK
  INTEGER owner
  TEXT purpose
  TIMESTAMP expires
}
users |o--o{ tokens : owner
files {
  UUID id PK
  INTEGER owner
  TEXT kind
  TIMESTAMP created
}
users |o--o{ files : owner
tutor_applications {
  INTEGER id PK
  TEXT status
  JSONB details
  UUID photo
  UUID document
  TEXT reason
  BOOLEAN paused
  INTEGER rate
  TEXT method
  TEXT account
}
files |o--o{ tutor_applications : document
users ||--o| tutor_applications : id
files |o--o{ tutor_applications : photo
subjects {
  INTEGER id PK
  TEXT name
}
topics {
  INTEGER id PK
  INTEGER subject
  TEXT name
}
subjects |o--o{ topics : subject
tutor_topics {
  INTEGER tutor PK
  INTEGER topic PK
}
topics ||--o{ tutor_topics : topic
tutor_applications ||--o{ tutor_topics : tutor
tutor_availability {
  INTEGER id PK
  INTEGER tutor
  TIMESTAMP starts
  TIMESTAMP ends
}
tutor_applications |o--o{ tutor_availability : tutor
problem_posts {
  INTEGER id PK
  INTEGER student
  TEXT title
  JSONB details
  TIMESTAMP starts
  INTEGER minutes
  INTEGER budget
  TEXT status
  UUID attachment
}
files |o--o{ problem_posts : attachment
users |o--o{ problem_posts : student
tutor_interests {
  INTEGER id PK
  INTEGER problem
  INTEGER tutor
  INTEGER rate
  TEXT message
  TIMESTAMP starts
}
problem_posts |o--o{ tutor_interests : problem
tutor_applications |o--o{ tutor_interests : tutor
bookings {
  INTEGER id PK
  INTEGER student
  INTEGER tutor
  INTEGER problem
  TEXT subject
  TEXT topic
  TEXT description
  TIMESTAMP starts
  TIMESTAMP ends
  TIMESTAMP expires
  INTEGER rate
  BIGINT estimate
  BIGINT advance
  INTEGER percent
  INTEGER commission
  TEXT status
  TEXT meeting
  INTEGER actual
  BIGINT total
  TIMESTAMP proposal
  INTEGER proposer
  TIMESTAMP created
}
problem_posts |o--o{ bookings : problem
users |o--o{ bookings : proposer
users ||--o{ bookings : student
tutor_applications ||--o{ bookings : tutor
reservations {
  INTEGER tutor PK
  TIMESTAMP instant PK
  INTEGER booking
}
bookings |o--o{ reservations : booking
tutor_applications ||--o{ reservations : tutor
booking_status_history {
  INTEGER id PK
  INTEGER booking
  TEXT status
  TIMESTAMP created
}
bookings |o--o{ booking_status_history : booking
payments {
  INTEGER id PK
  INTEGER booking
  TEXT stage
  TEXT method
  TEXT sender
  TEXT reference
  BIGINT amount
  UUID evidence
  TEXT status
  TEXT note
  TIMESTAMP created
}
bookings |o--o{ payments : booking
files |o--o{ payments : evidence
withdrawal_requests {
  INTEGER id PK
  INTEGER tutor
  BIGINT amount
  TEXT method
  TEXT account
  UUID request_key
  TEXT reference
  TEXT status
  TIMESTAMP created
}
tutor_applications |o--o{ withdrawal_requests : tutor
wallet_transactions {
  INTEGER id PK
  INTEGER tutor
  INTEGER booking
  INTEGER withdrawal
  TEXT event
  BIGINT available
  BIGINT reserved
  BIGINT commission
  BIGINT cash
  TIMESTAMP created
}
bookings |o--o{ wallet_transactions : booking
tutor_applications |o--o{ wallet_transactions : tutor
withdrawal_requests |o--o{ wallet_transactions : withdrawal
reviews {
  INTEGER booking PK
  INTEGER overall
  JSONB categories
  TEXT feedback
  BOOLEAN recommend
  TEXT response
  BOOLEAN hidden
  TEXT reported
  TIMESTAMP created
}
bookings ||--o| reviews : booking
disputes {
  INTEGER id PK
  INTEGER booking
  TEXT prior
  TEXT status
  TEXT reason
  TIMESTAMP created
}
bookings |o--o{ disputes : booking
dispute_messages {
  INTEGER id PK
  INTEGER dispute
  INTEGER author
  TEXT message
  UUID evidence
  TIMESTAMP created
}
users |o--o{ dispute_messages : author
disputes |o--o{ dispute_messages : dispute
files |o--o{ dispute_messages : evidence
refunds {
  INTEGER id PK
  INTEGER booking
  BIGINT amount
  TEXT reference
  TIMESTAMP created
}
bookings |o--o{ refunds : booking
admin_audit_logs {
  INTEGER id PK
  INTEGER actor
  TEXT action
  TEXT target
  TIMESTAMP created
}
users |o--o{ admin_audit_logs : actor
platform_settings {
  INTEGER id PK
  JSONB data
}
branding_versions {
  INTEGER id PK
  JSONB data
  TIMESTAMP created
}
notifications {
  INTEGER id PK
  INTEGER owner
  TEXT message
  BOOLEAN seen
  TIMESTAMP created
  INTEGER attempts
  TIMESTAMP next_attempt
  TIMESTAMP delivered
}
users |o--o{ notifications : owner
reminders {
  INTEGER booking PK
  TIMESTAMP starts PK
  TEXT kind PK
}
bookings ||--o{ reminders : booking
transfer_references {
  TEXT reference PK
  TEXT kind
}
```

Use alembic upgrade head in backend with DATABASE_URL set. Take an encrypted backup before any migration. To roll back, restore into a clean isolated database and switch consumers after reconciliation. Never edit an applied revision.
