# Cleanup Notes

## Checked

- `.gitignore`
- `.env.example`
- `requirements.txt`
- Root project files
- Documentation files
- Obvious temporary, backup, password, log, and SQLite file patterns

## Cleaned

- Expanded `.gitignore` to protect `.env`, virtual environments, Python cache files, media uploads, static build output, logs, local backups, SQL dumps, and secret/password text files.
- Rewrote `README.md` for GitHub portfolio presentation.
- Added `FEATURES.md`.
- Added `SETUP_GUIDE.md`.
- Added `PORTFOLIO_DESCRIPTION.md`.
- Added `screenshots/README.md` placeholder instructions.

## Should Not Be Committed

- `.env`
- `venv/`
- `env/`
- `media/`
- `staticfiles/`
- local backup/export files
- database dumps
- password or secret key text files
- `.log`, `.tmp`, `.bak`, `.backup`, `.dump`, `.sql` files

## Notes

- `requirements.txt` includes `reportlab` and `xhtml2pdf` because they are part of the existing setup check and print/PDF-ready project foundation.
- Existing planning documents such as `DATABASE_PLAN.md`, `PROJECT_STRUCTURE.md`, `REQUIREMENTS.md`, and `INSTALLATION_GUIDE.md` were left in place because they may be useful project documentation.
