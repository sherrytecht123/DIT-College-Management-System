import importlib
import os
import platform
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

REQUIRED_ENV_VARS = [
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "DB_HOST",
    "DB_PORT",
    "DEBUG",
    "SECRET_KEY",
    "ALLOWED_HOSTS",
]

REQUIRED_IMPORTS = {
    "django": "Django",
    "psycopg2": "psycopg2-binary",
    "dotenv": "python-dotenv",
    "webview": "pywebview",
    "openpyxl": "openpyxl",
    "reportlab": "reportlab",
    "xhtml2pdf": "xhtml2pdf",
    "PIL": "pillow",
    "whitenoise": "whitenoise",
}


def print_success(message: str) -> None:
    print(f"[OK] {message}")


def print_error(message: str) -> None:
    print(f"[ERROR] {message}")


def check_python_version() -> bool:
    version = sys.version_info
    print(f"Python: {platform.python_version()}")
    if version < (3, 11):
        print_error("Python 3.11 or newer is recommended for this project.")
        return False
    print_success("Python version looks good.")
    return True


def load_environment() -> bool:
    if not ENV_PATH.exists():
        print_error(".env file was not found. Copy .env.example to .env and add your DB password.")
        return False

    try:
        from dotenv import load_dotenv
    except ImportError:
        print_error("python-dotenv is not installed, so .env could not be loaded.")
        return False

    load_dotenv(ENV_PATH)
    print_success(".env file loaded.")
    return True


def check_required_env_vars() -> bool:
    ok = True
    for name in REQUIRED_ENV_VARS:
        if not os.getenv(name):
            print_error(f"Missing environment variable: {name}")
            ok = False
    if ok:
        print_success("Required environment variables are present.")
    return ok


def check_required_packages() -> bool:
    ok = True
    for import_name, package_name in REQUIRED_IMPORTS.items():
        try:
            importlib.import_module(import_name)
            print_success(f"{package_name} import succeeded.")
        except ImportError:
            print_error(f"{package_name} is not installed.")
            ok = False
    return ok


def check_postgresql_connection() -> bool:
    try:
        import psycopg2
    except ImportError:
        print_error("Cannot test PostgreSQL connection because psycopg2-binary is not installed.")
        return False

    try:
        connection = psycopg2.connect(
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            connect_timeout=5,
        )
        connection.close()
        print_success("PostgreSQL connection succeeded.")
        return True
    except Exception as exc:
        print_error(f"PostgreSQL connection failed: {exc}")
        return False


def main() -> int:
    results = [
        check_python_version(),
        load_environment(),
        check_required_env_vars(),
        check_required_packages(),
        check_postgresql_connection(),
    ]

    if all(results):
        print_success("Setup check completed successfully.")
        return 0

    print_error("Setup check found issues. Fix the messages above and run this script again.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
