import socket
import subprocess
import sys
import threading
import time
import traceback
import os
from pathlib import Path
from platform import machine

import webview


APP_TITLE = "National College of Science and Technology"
APP_URL = "http://127.0.0.1:8000/"
WEBVIEW2_ERROR = (
    "Microsoft Edge WebView2 Runtime is required. "
    "Please install WebView2 Runtime and restart the app."
)
BASE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
RUNTIME_BASE_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "NationalCollegeManagement" if getattr(sys, "frozen", False) else BASE_DIR
LOG_DIR = RUNTIME_BASE_DIR / "logs"
ERROR_LOG = LOG_DIR / "app_error.log"
server_process = None
MANAGE_COMMANDS = {"check", "migrate", "makemigrations", "createsuperuser", "collectstatic", "shell", "runserver"}
server_log_handle = None


def log_error(message: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with ERROR_LOG.open("a", encoding="utf-8") as log_file:
        log_file.write("\n" + "=" * 80 + "\n")
        log_file.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
        log_file.write(message.rstrip() + "\n")


def show_error_dialog(message: str) -> None:
    if sys.platform.startswith("win"):
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, message, APP_TITLE, 0x10)
            return
        except Exception:
            pass
    print(message)


def _is_new_webview2_version(current_version: str, installed_version: str) -> bool:
    installed_parts = installed_version.split(".")
    current_parts = current_version.split(".")
    for index, installed_part in enumerate(installed_parts):
        if len(current_parts) > index:
            try:
                return int(installed_part) >= int(current_parts[index])
            except ValueError:
                return False
    return False


def is_webview2_runtime_available() -> bool:
    if not sys.platform.startswith("win"):
        return True

    try:
        import winreg
    except Exception:
        return False

    def read_edge_build(root, key_guid: str) -> str:
        try:
            if machine() == "x86" or root == winreg.HKEY_CURRENT_USER:
                registry_path = rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{key_guid}"
            else:
                registry_path = rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{key_guid}"
            with winreg.OpenKey(root, registry_path) as registry_key:
                build, _ = winreg.QueryValueEx(registry_key, "pv")
                return str(build)
        except Exception:
            return "0"

    runtime_keys = (
        "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
        "{2CD8A007-E189-409D-A2C8-9AF4EF3C72AA}",
        "{0D50BFEC-CD6A-4F9A-964C-C7416E3ACB10}",
        "{65C35B14-6C1D-4122-AC46-7148CC9D6497}",
    )

    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full",
        ) as net_key:
            release, _ = winreg.QueryValueEx(net_key, "Release")
            if release < 394802:
                return False
    except Exception:
        return False

    for key_guid in runtime_keys:
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            if _is_new_webview2_version("86.0.622.0", read_edge_build(root, key_guid)):
                return True
    return False


def get_app_title() -> str:
    try:
        import os

        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
        import django

        django.setup()
        from apps.colleges.models import College

        college = College.objects.order_by("id").first()
        return college.name if college else APP_TITLE
    except Exception:
        return APP_TITLE


def wait_for_server(host: str = "127.0.0.1", port: int = 8000, timeout: int = 30) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if server_process and server_process.poll() is not None:
            return False
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def start_django_server() -> subprocess.Popen:
    global server_log_handle
    manage_py = BASE_DIR / "manage.py"
    if getattr(sys, "frozen", False):
        command = [
            sys.executable,
            "runserver",
            "127.0.0.1:8000",
            "--noreload",
        ]
    else:
        command = [
            sys.executable,
            str(manage_py),
            "runserver",
            "127.0.0.1:8000",
            "--noreload",
        ]
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    server_log_handle = ERROR_LOG.open("a", encoding="utf-8")
    server_log_handle.write("\n" + "=" * 80 + "\n")
    server_log_handle.write(time.strftime("%Y-%m-%d %H:%M:%S") + " Starting Django server\n")
    server_log_handle.flush()
    return subprocess.Popen(
        command,
        cwd=str(BASE_DIR),
        stdout=server_log_handle,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0,
    )


def run_manage_command(args: list[str]) -> None:
    import os

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    if getattr(sys, "frozen", False) and args and args[0] == "runserver" and "--noreload" not in args:
        args = [*args, "--noreload"]
    execute_from_command_line(["manage.py", *args])


def run_server_in_background() -> threading.Thread:
    def target() -> None:
        global server_process
        server_process = start_django_server()

    thread = threading.Thread(target=target, name="django-server", daemon=True)
    thread.start()
    return thread


def main() -> None:
    try:
        if not is_webview2_runtime_available():
            log_error(WEBVIEW2_ERROR)
            show_error_dialog(WEBVIEW2_ERROR)
            return

        if not wait_for_server(timeout=2):
            run_server_in_background()
        if not wait_for_server():
            raise RuntimeError(f"Server failed to start. Please check {ERROR_LOG}")

        app_title = get_app_title()
        webview.create_window(
            app_title,
            APP_URL,
            width=1400,
            height=850,
            min_size=(1100, 700),
        )
        webview.start(gui="edgechromium")
    except Exception as exc:
        log_error(f"Unable to start {APP_TITLE}: {exc}\n{traceback.format_exc()}")
        if "WebView2" in str(exc) or "edgechromium" in str(exc).lower():
            show_error_dialog(WEBVIEW2_ERROR)
        else:
            show_error_dialog(f"Server failed to start. Please check logs.\n\n{ERROR_LOG}")
        raise
    finally:
        global server_process, server_log_handle
        if server_process and server_process.poll() is None:
            server_process.terminate()
        if server_log_handle:
            server_log_handle.close()
            server_log_handle = None


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "run":
        main()
    elif args and args[0] in MANAGE_COMMANDS:
        run_manage_command(args)
    elif args and args[0].endswith("manage.py") and len(args) > 1:
        run_manage_command(args[1:])
    else:
        main()
