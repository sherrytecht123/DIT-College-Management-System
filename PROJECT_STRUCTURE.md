# Project Structure

```text
dit_college_management/
|-- manage.py
|-- desktop_app.py
|-- requirements.txt
|-- README.md
|-- REQUIREMENTS.md
|-- DATABASE_PLAN.md
|-- INSTALLATION_GUIDE.md
|-- PROJECT_STRUCTURE.md
|-- setup_check.py
|-- .env.example
|-- .gitignore
|-- config/
|-- apps/
|-- templates/
|-- static/
|-- media/
```

## Root Files

- `manage.py`: Django command runner.
- `desktop_app.py`: Starts Django locally and opens it in a pywebview desktop window.
- `requirements.txt`: Python dependencies.
- `setup_check.py`: Verifies Python, `.env`, packages, and PostgreSQL connectivity.
- `.env.example`: Safe template for local environment variables.
- `.gitignore`: Prevents secrets, virtual environments, caches, and generated files from being committed.

## Documentation

- `README.md`: Short project overview and setup summary.
- `REQUIREMENTS.md`: Functional, non-functional, security, reporting, and SaaS requirements.
- `DATABASE_PLAN.md`: PostgreSQL and future schema strategy.
- `INSTALLATION_GUIDE.md`: Beginner-friendly Windows installation steps.
- `PROJECT_STRUCTURE.md`: Explanation of folders and files.

## `config/`

The main Django project package.

- `settings.py`: Environment-based Django settings using PostgreSQL.
- `urls.py`: Project URL routing, including auth and core routes.
- `wsgi.py`: WSGI entry point for production hosting.
- `asgi.py`: ASGI entry point for async-capable hosting.

## `apps/`

All Django apps live here.

- `core`: Home route, dashboard route, and shared abstract base models.
- `accounts`: User profile foundation and future role-related code.
- `colleges`: College model for multi-tenant SaaS readiness.
- `students`: Reserved for student management.
- `courses`: Reserved for course management.
- `batches`: Reserved for batch management.
- `fees`: Reserved for fee structures and ledgers.
- `payments`: Reserved for payment records.
- `attendance`: Reserved for attendance records.
- `reports`: Reserved for reporting workflows.
- `receipts`: Reserved for printable receipts.

## `templates/`

Project-level Django templates.

- `base.html`: Shared Bootstrap layout.
- `auth/login.html`: Login page.
- `dashboard/index.html`: Initial dashboard placeholder.

## `static/`

Static assets for CSS, JavaScript, and images.

- `css/style.css`: Custom project styling.
- `js/`: JavaScript files.
- `images/`: Image assets.

## `media/`

Local uploaded files during development. This folder is ignored by Git except for its placeholder file.
