# Install After Setup

The installer installs the National College Management System application files only. PostgreSQL and Microsoft Edge WebView2 Runtime are required separately.

## 1. Install Microsoft Edge WebView2 Runtime

The desktop app uses Microsoft Edge Chromium through WebView2. If WebView2 Runtime is missing, the browser at `http://127.0.0.1:8000/` may still work, but the desktop app will not start correctly.

Install Microsoft Edge WebView2 Runtime from Microsoft, then restart the app.

If the desktop app layout looks broken, the sidebar wraps, or you see an MSHTML/Internet Explorer warning, install or repair WebView2 Runtime.

## 2. Install PostgreSQL

Install PostgreSQL on the target Windows PC. During installation, remember the password for the `postgres` user.

Recommended database settings:

```env
DB_NAME=dit_college_db
DB_USER=postgres
DB_HOST=localhost
DB_PORT=5432
```

## 3. Create the Database

Open pgAdmin or PostgreSQL command line tools and create a database named:

```text
dit_college_db
```

## 4. Create `.env`

Open the installed app folder:

```text
C:\Program Files\National College Management System
```

Copy `.env.example` and rename the copy to `.env`.

Edit `.env`:

```env
DB_NAME=dit_college_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
DEBUG=False
SECRET_KEY=change-this-secret-key
ALLOWED_HOSTS=127.0.0.1,localhost
```

Use a private, unique `SECRET_KEY`. Do not share the `.env` file.

## 5. Run Migrations

From the installed app folder, run:

```bat
run_migrations.bat
```

Or from Command Prompt:

```bat
NationalCollegeManagement.exe migrate
```

## 6. Create Admin User

From the installed app folder, run:

```bat
create_admin.bat
```

Or from Command Prompt:

```bat
NationalCollegeManagement.exe createsuperuser
```

## 7. Start the App

Use the desktop shortcut:

```text
National College Management System
```

You can also run:

```bat
run_app.bat
```

or:

```bat
NationalCollegeManagement.exe run
```

Double-clicking `NationalCollegeManagement.exe` also starts the desktop app.

## Useful Commands

```bat
NationalCollegeManagement.exe check
NationalCollegeManagement.exe migrate
NationalCollegeManagement.exe createsuperuser
NationalCollegeManagement.exe run
```

## Important Safety Notes

- Do not put real passwords in `.env.example`.
- Do not delete `.env` after setup.
- Keep daily JSON backups from the app.
- Keep weekly PostgreSQL backups using `pg_dump`.
