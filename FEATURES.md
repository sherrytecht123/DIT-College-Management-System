# Features

## Authentication

- Login and logout using Django authentication.
- Protected module pages for authenticated users only.
- Admin profile and password update support.

## Dashboard

- Shows student, course, batch, fee, and payment summaries.
- Displays recent students, latest payments, courses, batches, and fee structures.
- Uses real database data and dynamic college branding.

## Students

- Add, edit, view, search, filter, and delete/deactivate students.
- Tracks roll number, father name, contact details, course, batch, fees, and status.
- Student detail includes payment history and attendance summary.

## Courses

- Manage institute courses with duration, fee, description, and status.
- Course detail shows related batches and students.
- Search and status filtering are available.

## Batches

- Manage batch names, timing, dates, course assignment, and status.
- Supports flexible batch numbers such as Batch 11, Batch 12, and future batches.
- Protects batches with linked students or attendance records.

## Fees

- Course and batch-based fee structures.
- Prevents duplicate fee structure records for the same college, course, and batch.
- Blocks negative fee values and calculates total fee display.

## Payments

- Record student fee payments by course, batch, and student.
- Prevents zero, negative, and over-balance payments.
- Auto-generates receipt numbers and records the receiving user.

## Receipts

- Automatically creates receipts after payments.
- Shows student, payment, course, batch, balance, and received-by information.
- Includes clean printable receipt pages.

## Attendance

- Mark attendance by course, batch, and date.
- Supports Present, Absent, and Leave statuses.
- Updates existing student/date records instead of creating duplicates.

## Reports

- Student, fee collection, dues, attendance, batch, and course reports.
- Supports filtering, print views, and Excel export.
- Uses clean report tables suitable for office use.

## Settings

- College profile, logo, contact details, and registration information.
- Admin profile and receipt settings.
- Dynamic branding across dashboard, sidebar, receipts, and reports.

## Backup

- JSON backup export for important app data.
- Does not export user passwords or password hashes.
- Restore page is intentionally protected as a safety placeholder.

## Global Search

- `/search/?q=` searches students, payments, receipts, courses, and batches.
- Respects logged-in user's college scope.
- Provides grouped result tables with quick view links.

## Bulk Actions

- Select multiple records from major list pages.
- Confirmation page before deletion.
- Safe handling for linked students, protected courses/batches, and financial records.

## Desktop App

- `desktop_app.py` launches Django locally and opens the app in pywebview.
- Uses dynamic college title when available.
- Designed for Windows desktop usage.
