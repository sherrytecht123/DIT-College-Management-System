# Packaging Guide

This guide builds the Windows desktop executable and installer for the National College of Science and Technology College Management System.

## Requirements

- Windows 10 or Windows 11
- Python installed
- Project virtual environment with app requirements installed
- PyInstaller
- Inno Setup 6
- PostgreSQL installed on target PCs separately
- Microsoft Edge WebView2 Runtime installed on target PCs separately

Install project dependencies if needed:

```bat
venv\Scripts\activate
python -m pip install -r requirements.txt
```

`build_exe.bat` installs PyInstaller automatically if it is missing.

## Build the Executable

From the project folder:

```bat
build_exe.bat
```

Expected output:

```text
dist\NationalCollegeManagement\NationalCollegeManagement.exe
```

This is a PyInstaller one-folder build. One-folder is preferred for Django reliability because templates, static files, and app modules remain easier to inspect and ship.

## Build the Installer

Install Inno Setup 6 first, then run:

```bat
build_installer.bat
```

Expected output:

```text
installer\Output\NCST_Setup.exe
```

The installer installs to:

```text
C:\Program Files\National College Management System
```

It creates:

- Desktop shortcut: `National College Management System`
- Start Menu shortcut: `National College Management System`
- Start Menu helpers: `Run Migrations`, `Create Admin User`

## PostgreSQL Setup on Target PC

The installer does not silently install PostgreSQL.

On the target PC:

1. Install Microsoft Edge WebView2 Runtime.
2. Install PostgreSQL.
3. Create database `dit_college_db`.
4. Copy `.env.example` to `.env` in the installed app folder.
5. Set the real PostgreSQL password in `.env`.
6. Run migrations.
7. Create the admin user.

Required `.env` values:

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

Never include a real `.env` file in the installer.

## First Run Commands

From the installed folder:

```bat
run_migrations.bat
create_admin.bat
run_app.bat
```

Equivalent executable command modes:

```bat
NationalCollegeManagement.exe check
NationalCollegeManagement.exe migrate
NationalCollegeManagement.exe createsuperuser
NationalCollegeManagement.exe run
```

Double-clicking `NationalCollegeManagement.exe` starts the desktop app.

## Testing the Installer

Use a clean Windows test machine if possible.

1. Install Microsoft Edge WebView2 Runtime.
2. Install PostgreSQL.
3. Install `NCST_Setup.exe`.
4. Create `.env` from `.env.example`.
5. Run `run_migrations.bat`.
6. Run `create_admin.bat`.
7. Start the app from the desktop shortcut.
8. Login and test Dashboard, Students, Fees, Payments, Receipts, Attendance, Reports, Settings, Backup.

## Troubleshooting

### Missing `.env`

If the app closes immediately or reports missing environment variables, create `.env` beside `NationalCollegeManagement.exe`.

### Database Connection Error

Check:

- PostgreSQL service is running.
- Database `dit_college_db` exists.
- `.env` password is correct.
- `DB_HOST=localhost`
- `DB_PORT=5432`

### Static Files Not Loading

Rebuild the executable:

```bat
build_exe.bat
```

Confirm `static` and `templates` are included in `dist\NationalCollegeManagement`.

### Desktop Layout Broken or MSHTML Warning

Install or repair Microsoft Edge WebView2 Runtime on the target PC. The desktop app intentionally requires Edge Chromium/WebView2 and should not fall back to MSHTML/Internet Explorer.

### Inno Setup Not Found

Install Inno Setup 6, then run:

```bat
build_installer.bat
```

### PyInstaller Import Error

Reinstall requirements and rebuild:

```bat
venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install pyinstaller
build_exe.bat
```

## Files Added for Packaging

- `desktop_app.spec`
- `build_exe.bat`
- `build_installer.bat`
- `run_app.bat`
- `run_migrations.bat`
- `create_admin.bat`
- `installer\NCST_Setup.iss`
- `INSTALL_AFTER_SETUP.md`
- `PACKAGING_GUIDE.md`
