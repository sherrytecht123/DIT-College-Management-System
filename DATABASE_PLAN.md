# Database Plan

## PostgreSQL Plan

The project uses PostgreSQL only. The initial database name is `dit_college_db`.

Connection values are loaded from `.env`:

- `DB_NAME=dit_college_db`
- `DB_USER=postgres`
- `DB_PASSWORD`
- `DB_HOST=localhost`
- `DB_PORT=5432`

## Main Future Tables

- colleges
- users
- user_profiles
- roles and permissions
- students
- courses
- batches
- enrollments
- fee_structures
- student_fee_ledgers
- payments
- receipts
- attendance_records
- report_exports
- audit_logs
- settings

## Multi-Tenant `college_id` Strategy

Every future business table should include a required `college_id` foreign key to the colleges table. Shared reference tables may be global only when the data is truly system-wide.

Application queries must filter by the active user college. Reports, receipts, and exports must also include college filtering.

## Relationships

- College has many users through user profiles.
- College has many students, courses, batches, fees, payments, receipts, and attendance records.
- Course has many batches.
- Student may enroll in one or more batches over time.
- Student has many fee ledger entries.
- Payment belongs to student and college.
- Receipt belongs to payment and college.

## Student Fee Balance Logic

Future fee balance should be ledger-based:

- Charges increase balance.
- Discounts reduce balance.
- Payments reduce balance.
- Refunds or reversals are separate ledger entries.
- Current balance is the sum of ledger entries for a student and college.

This approach keeps payment history auditable.

## Receipt Number Strategy

Receipt numbers should be unique per college and financial year. A recommended format is:

`COLLEGECODE-FY-000001`

Receipt creation should use a database transaction to avoid duplicate numbers.

## Indexing Suggestions

- Index all `college_id` fields.
- Index student registration numbers per college.
- Index receipt numbers per college.
- Index payment dates.
- Index attendance dates.
- Use composite indexes such as `(college_id, student_id)` and `(college_id, created_at)` where reports need them.

## Future SaaS Considerations

- Tenant isolation must be enforced in services, views, forms, and reports.
- Super admins may access multiple colleges.
- College admins should access only their own college.
- Consider audit logs for sensitive financial actions.
- Add backup and restore workflows before production SaaS launch.
