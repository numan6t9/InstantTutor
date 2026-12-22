# Internal security assessment

This is an engineering review. Independent audit, legal review and payment-provider clearance remain open.

- Argon2 password hashes, hashed session and redemption tokens, 8-hour HttpOnly Strict cookies, Secure outside local development, exact origin and custom header for writes. Administrator bootstrap is one-time. Remote administrators require TOTP. Protect the seed at rest and restrict database backups.
- Local verification links bypass email ownership. Never publish the local build or expose it through a tunnel. Keep private test documents synthetic. Nonlocal operation requires HTTPS and a real sender.
- Uploaded images are decoded, dimension checked, stripped and re-encoded as WebP. The server authenticates private reads. SVG, PDF, antivirus scanning, automatic retention cleanup and signed downloads are outstanding. Set proxy request limits, enforce content security policy and isolate storage credentials before launch.
- Aggregate rate limits are process-local. A reverse proxy can collapse many users into one address. Configure trusted proxy handling and distributed limits, especially for resets and MFA. Review login enumeration and MFA recovery before launch.
- Manual transfer approval requires comparing the provider record, payee, amount, reference and sender in an authorized statement. Screenshots do not establish receipt. Leave both collection numbers empty until provider permission. Require independent reconciliation of manual payouts and refunds. A dispute after earnings are spent requires staff escalation. Test failed and delayed transfers before enabling withdrawals.
- Keep production data outside development, logs and Git. Review public text for inadvertent contact details, set deletion and retention schedules, record guardian/age requirements where applicable and obtain local counsel review. No legal conclusion is implied.
