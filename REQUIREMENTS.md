# Requirements

## Project Overview

National College of Science and Technology is a professional college administration platform. The first version is a Windows desktop app using Django, PostgreSQL, and pywebview. The architecture must also support a future web SaaS product.

## Purpose

The system will help DIT colleges manage students, courses, batches, fees, payments, attendance, receipts, reports, users, and settings from one maintainable application.

## Target Users

- College owners
- Administrators
- Accountants
- Teachers
- Reception staff
- Future SaaS platform administrators

## Desktop App Requirement

The application must run as a Windows desktop app through pywebview without opening the system browser manually. Django remains the application backend.

## Future SaaS Requirement

The same Django project should be deployable to a VPS later. The data model must be college-based from the beginning so future hosted tenants can be isolated by college.

## Functional Requirements

- Dashboard: show summary information and navigation after login.
- Students: manage admissions, student profiles, status, and history.
- Courses: manage DIT courses, duration, fee defaults, and active status.
- Batches: assign students to class batches and schedules.
- Fees: define fee structures, monthly dues, discounts, fines, and balances.
- Payments: record student payments and payment methods.
- Attendance: record and report student attendance.
- Reports: generate operational and financial reports.
- Receipts: print and export payment receipts.
- Settings: manage college, academic, financial, and application settings.
- User Roles and Permissions: restrict features by user role.
- College Management: support one or more colleges for future SaaS tenancy.

## Non-Functional Requirements

- Clean Django app separation.
- PostgreSQL only.
- No hard-coded secrets.
- Beginner-friendly code and documentation.
- Maintainable templates and static files.
- Ready for Git and GitHub.
- Easy local Windows setup.

## User Roles

- Super Admin: full system and future SaaS control.
- College Admin: full control for one college.
- Accountant: fee, payment, receipt, and financial report access.
- Teacher: attendance and limited student access.
- Staff: front desk and student support access.

## Multi-Tenant Requirement

All future business records should include a `college_id` relationship. Queries, reports, receipts, and permissions must respect the active college context.

## Security Requirements

- Use Django authentication.
- Store secrets in `.env`.
- Use role-based permissions.
- Protect tenant data by filtering on college.
- Keep `DEBUG=False` in production.
- Configure production `ALLOWED_HOSTS`.

## Reporting Requirements

- Payment receipts should be printable.
- Financial reports should support PDF and Excel exports.
- Attendance and student reports should support filtering by college, course, batch, and date.

## Backup Requirements

- PostgreSQL backups must be scheduled for production.
- Local desktop users should receive clear backup guidance.
- Uploaded media should be included in backup planning.

## Future Hosting Requirements

- VPS deployment with PostgreSQL.
- Static files served with WhiteNoise or a production web server.
- Environment variables configured on the server.
- HTTPS enabled.
- Regular database backups.

## Acceptance Criteria

- The project starts without SQLite configuration.
- Environment settings are loaded from `.env`.
- Login, logout, home, and dashboard routes exist.
- pywebview can launch the local Django app.
- PostgreSQL is the only configured database engine.
- Future apps are scaffolded without incomplete business features.
