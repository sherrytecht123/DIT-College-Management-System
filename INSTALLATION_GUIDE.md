# Installation Guide

## 1. Check Python

Open PowerShell and run:

```powershell
python --version
```

Python 3.11 or newer is recommended.

## 2. Check PostgreSQL

Confirm PostgreSQL is installed and running. Open pgAdmin and make sure you can connect to the local PostgreSQL server.

## 3. Check Git

Run:

```powershell
git --version
```

Install Git for Windows if the command is missing.

## 4. VS Code Setup

Install Visual Studio Code and the Python extension. Open this project folder in VS Code.

## 5. Create Database in pgAdmin

In pgAdmin, create a database named:

```text
dit_college_db
```

The database owner can be `postgres`.

## 6. Create `.env`

Copy `.env.example` and rename the copy to `.env`.

Update:

```text
DB_PASSWORD=your_real_postgres_password
SECRET_KEY=use-a-new-secret-key
```

Do not commit `.env` to Git.

## 7. Create Virtual Environment

Run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then activate again.

## 8. Install Dependencies

Run:

```powershell
pip install -r requirements.txt
```

## 9. Run Setup Check

Run:

```powershell
python setup_check.py
```

Fix any reported issues before continuing.

## 10. Run Migrations

Run:

```powershell
python manage.py migrate
```

## 11. Create Superuser

Run:

```powershell
python manage.py createsuperuser
```

Follow the prompts.

## 12. Run Django Web App

Run:

```powershell
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

## 13. Run Desktop App

Run:

```powershell
python desktop_app.py
```

The app opens in a pywebview desktop window titled `National College of Science and Technology`.
