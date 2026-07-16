# Backup Strategy

This project supports JSON backup export and a guarded JSON restore flow inside the app. JSON backups are useful for day-to-day application data movement, but official college data should also be protected with PostgreSQL database backups.

## Daily

- Download a JSON backup from **Settings > Backup & Restore** at the end of each working day.
- Confirm the downloaded file is stored outside the project folder.
- Keep the latest daily backup easy to find.

## Weekly

- Create a PostgreSQL database backup with `pg_dump`.
- Store the database dump separately from the JSON backup.

```powershell
pg_dump -U postgres -d dit_college_db -F c -f backups/dit_college_db_backup.dump
```

Restore a PostgreSQL dump only when you intentionally want a database-level restore:

```powershell
pg_restore -U postgres -d dit_college_db backups/dit_college_db_backup.dump
```

## Backup Storage

- Keep one copy on the college PC.
- Keep one copy on a USB drive.
- Keep one copy on Google Drive or OneDrive.

## Important Warning

Test restore on a copy before using it on official data when possible. The in-app restore creates a pre-restore JSON backup automatically, but database-level backups are still the strongest safety net.
