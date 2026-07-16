# National College of Science and Technology - College Management System

A desktop-ready Django + PostgreSQL college management system for managing students, courses, batches, fees, payments, receipts, attendance, reports, and settings.

This project was built as a real-world institute management system and portfolio project. It demonstrates practical Django development, PostgreSQL-backed business workflows, desktop app integration, reporting, authentication, and a polished administrative user interface.

## Tech Stack

- Django
- PostgreSQL
- Bootstrap 5 and custom CSS
- pywebview desktop launcher
- openpyxl Excel export
- Print-ready reports and receipts
- WhiteNoise static file support

## Key Features

- Dashboard with real database summaries
- Global search across students, payments, receipts, courses, and batches
- Student management with profiles, balances, payment history, and attendance summary
- Course and batch management
- Fee structure management
- Payment recording with receipt generation
- Printable receipts
- Attendance marking and batch attendance reports
- Reports with Excel export
- Settings, college profile, receipt settings, and admin profile
- Backup export
- Bulk select and bulk delete/deactivate actions
- Modern Soft Glass Academic Theme
- Windows desktop launcher using pywebview

## Installation Guide

### 1. Clone the Project

```bash
git clone <your-repository-url>
cd Dit_Mangement_System
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Requirements

```bash
pip install -r requirements.txt
```

### 4. Create PostgreSQL Database

Create a PostgreSQL database named:

```text
dit_college_db
```

You can create it using pgAdmin or the PostgreSQL command line.

### 5. Create `.env`

Copy `.env.example` to `.env` and update the values:

```env
DB_NAME=dit_college_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password_here
DB_HOST=localhost
DB_PORT=5432
DEBUG=True
SECRET_KEY=change-this-secret-key
ALLOWED_HOSTS=127.0.0.1,localhost
```

Never commit your real `.env` file.

### 6. Run Migrations

```bash
python manage.py migrate
```

### 7. Create Superuser

```bash
python manage.py createsuperuser
```

### 8. Seed Initial Data

```bash
python manage.py seed_initial_data
```

### 9. Run Web App

```bash
python manage.py runserver
```

Default local URLs:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/admin/`

### 10. Run Desktop App

```bash
python desktop_app.py
```

The desktop launcher starts Django locally and opens the app inside a pywebview window.

## Useful Commands

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_initial_data
python manage.py runserver
python desktop_app.py
```

## Portfolio Note

This project demonstrates Django, PostgreSQL, desktop app integration, CRUD workflows, authentication, financial records, printable receipts, Excel reports, multi-module search, bulk actions, and real-world institute management logic. It is suitable for a GitHub portfolio, LinkedIn project showcase, and MS scholarship application portfolio.

