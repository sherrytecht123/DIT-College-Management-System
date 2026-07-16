# Setup Guide

This guide explains how to run the National College of Science and Technology College Management System on a local Windows machine.

## Required Tools

- Python 3.11 or newer recommended
- PostgreSQL
- pgAdmin, optional but beginner-friendly
- Git, optional for cloning from GitHub
- A terminal such as PowerShell or Command Prompt

## 1. Create PostgreSQL Database

### Using pgAdmin

1. Open pgAdmin.
2. Connect to your PostgreSQL server.
3. Right-click `Databases`.
4. Select `Create` then `Database`.
5. Enter database name:

```text
dit_college_db
```

6. Save the database.

## 2. Create Virtual Environment

Open the project folder in a terminal and run:

```bash
python -m venv venv
venv\Scripts\activate
```

## 3. Install Packages

```bash
pip install -r requirements.txt
```

## 4. Configure `.env`

Copy `.env.example` and rename the copy to `.env`.

Example:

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

Use your real PostgreSQL password in `.env`. Do not upload `.env` to GitHub.

## 5. Run Setup Checks

```bash
python setup_check.py
```

This checks packages, environment variables, and PostgreSQL connection.

## 6. Run Migrations

```bash
python manage.py migrate
```

## 7. Create Admin User

```bash
python manage.py createsuperuser
```

Follow the prompts to create username, email, and password.

## 8. Seed Initial Data

```bash
python manage.py seed_initial_data
```

This creates starter college, courses, batches, students, payments, and receipts.

## 9. Run Web App

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

Admin panel:

```text
http://127.0.0.1:8000/admin/
```

## 10. Run Desktop App

```bash
python desktop_app.py
```

The desktop app starts the local Django server and opens a pywebview window.

## Common Errors and Solutions

### Django is not installed

Activate the virtual environment and install requirements:

```bash
venv\Scripts\activate
pip install -r requirements.txt
```

### Missing environment variable

Check that `.env` exists and contains all required values from `.env.example`.

### PostgreSQL connection error

Confirm:

- PostgreSQL is running.
- Database `dit_college_db` exists.
- `.env` has the correct username and password.
- `DB_HOST=localhost` and `DB_PORT=5432` are correct for your system.

### Port 8000 already in use

Stop the existing Django server or run:

```bash
python manage.py runserver 127.0.0.1:8001
```

### Static files do not update

Hard refresh the browser with `Ctrl + F5`.
