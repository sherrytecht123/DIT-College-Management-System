# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files, collect_submodules
from pathlib import Path


block_cipher = None

def collect_project_files(source, target):
    ignored_dirs = {"__pycache__", "venv", "build", "dist", "backups", "media"}
    ignored_files = {".env"}
    ignored_suffixes = {".pyc", ".pyo"}
    files = []
    source_path = Path(source)
    for path in source_path.rglob("*"):
        if path.is_dir():
            continue
        parts = set(path.parts)
        if parts & ignored_dirs:
            continue
        if path.name in ignored_files or path.suffix in ignored_suffixes:
            continue
        relative_parent = path.relative_to(source_path).parent
        target_dir = Path(target) / relative_parent
        files.append((str(path), str(target_dir)))
    return files

project_datas = [
    ("manage.py", "."),
    (".env.example", "."),
    ("INSTALL_AFTER_SETUP.md", "."),
    ("PACKAGING_GUIDE.md", "."),
    ("run_app.bat", "."),
    ("run_migrations.bat", "."),
    ("create_admin.bat", "."),
]

for source_dir in ["apps", "config", "templates", "static", "staticfiles"]:
    project_datas += collect_project_files(source_dir, source_dir)

module_groups = [
    "django",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "whitenoise",
    "dotenv",
    "webview",
    "psycopg2",
    "openpyxl",
    "PIL",
    "apps.accounts",
    "apps.attendance",
    "apps.batches",
    "apps.colleges",
    "apps.core",
    "apps.courses",
    "apps.fees",
    "apps.payments",
    "apps.receipts",
    "apps.reports",
    "apps.settings_app",
    "apps.students",
]

hiddenimports = []
for module_name in module_groups:
    hiddenimports += collect_submodules(module_name)

hiddenimports += [
    "django.middleware.security",
    "django.middleware.common",
    "django.middleware.csrf",
    "django.contrib.auth.middleware",
    "django.contrib.messages.middleware",
    "django.middleware.clickjacking",
    "django.template.context_processors",
    "django.contrib.auth.context_processors",
    "django.contrib.messages.context_processors",
    "whitenoise.middleware",
    "config.settings",
    "config.urls",
    "config.wsgi",
    "config.asgi",
]

datas = project_datas
for package_name in ["django", "django.contrib.admin", "whitenoise", "openpyxl", "PIL", "webview"]:
    datas += collect_data_files(package_name)

a = Analysis(
    ["desktop_app.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "unittest"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NationalCollegeManagement",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="NationalCollegeManagement",
)
