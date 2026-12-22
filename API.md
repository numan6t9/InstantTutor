# HTTP API

Open the API origin at /docs for interactive Swagger documentation. The browser calls /api/v1 through the Next.js origin. Use the session cookie, the exact configured Origin and X-Instant header equal to 1 for writes. Send JSON except for multipart file uploads. Datetimes include an offset. Amounts are integer poisha except the settings minimum in whole taka. Validation errors return 422, authorization errors 401 or 403 and conflicts 409. See openapi.json for request schemas. Some responses are dynamically shaped.

| Method | Path | Operation |
|---|---|---|
| POST | `/api/v1/register` | Register |
| POST | `/api/v1/login` | Login |
| POST | `/api/v1/logout` | Logout |
| POST | `/api/v1/forgot` | Forgot |
| POST | `/api/v1/password` | Password |
| POST | `/api/v1/redeem` | Redeem |
| POST | `/api/v1/bookings` | Book |
| POST | `/api/v1/bookings/{i}/payments` | Pay |
| POST | `/api/v1/payments/{i}` | Verify |
| POST | `/api/v1/bookings/{i}` | Session |
| POST | `/api/v1/disputes/{i}` | Resolve |
| POST | `/api/v1/withdrawals` | Withdraw |
| POST | `/api/v1/withdrawals/{i}` | Payout |
| POST | `/api/v1/files/{kind}` | Upload |
| GET | `/api/v1/public/{key}` | Public |
| GET | `/api/v1/files/{key}` | Private |
| POST | `/api/v1/apply` | Apply |
| POST | `/api/v1/profile` | Edit |
| POST | `/api/v1/destination` | Destination |
| POST | `/api/v1/applications/{i}` | Approve |
| POST | `/api/v1/slots` | Slot |
| POST | `/api/v1/slots/{i}/remove` | Remove |
| GET | `/api/v1/tutors` | Search |
| POST | `/api/v1/problems` | Post |
| POST | `/api/v1/problems/{i}` | Offer |
| POST | `/api/v1/interests/{i}/remove` | Retract |
| POST | `/api/v1/reviews/{i}` | Review |
| POST | `/api/v1/reviews/{i}/action` | React |
| GET | `/api/v1/ready` | Ready |
| GET | `/api/v1/config` | Config |
| POST | `/api/v1/brand` | Publish |
| POST | `/api/v1/settings` | Configure |
| POST | `/api/v1/users/{i}` | Manage |
| POST | `/api/v1/read` | Read |
| GET | `/api/v1/dashboard` | Dashboard |
| POST | `/api/v1/revoke` | Revoke |
| POST | `/api/v1/mobile` | Mobile |
