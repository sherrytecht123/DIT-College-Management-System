import json
import os
import platform
from datetime import datetime

import django
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import FileResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.attendance.models import Attendance
from apps.batches.models import Batch
from apps.colleges.models import College
from apps.courses.models import Course
from apps.fees.models import FeeStructure
from apps.payments.models import Payment
from apps.receipts.models import Receipt
from apps.students.models import Student

from apps.accounts.models import UserProfile
from .forms import AdminProfileForm, AdminUserForm, CollegeProfileForm, ReceiptSettingsForm
from .backup_utils import (
    backup_summary,
    build_backup_data,
    create_pre_restore_backup,
    get_backup_root,
    latest_backup_file,
    remove_restore_upload,
    restore_backup,
    save_restore_upload,
    write_backup_file,
)
from .utils import get_or_create_college_settings, get_user_college


@login_required
def settings_dashboard(request):
    cards = [
        ("College Profile", "Edit college identity, logo, contact, and registration details.", "settings_app:college"),
        ("Admin Profile", "Update your admin contact details and profile image.", "settings_app:profile"),
        ("Receipt Settings", "Configure receipt prefix, footer, currency, logo, and signature.", "settings_app:receipts"),
        ("Backup & Restore", "Export important college data to a JSON backup file.", "settings_app:backup"),
        ("System Information", "Review app, database, counts, and current user information.", "settings_app:system"),
    ]
    return render(request, "settings/settings_dashboard.html", {"cards": cards})


@login_required
def college_profile(request):
    college = get_user_college(request.user)
    if not college:
        college = College.objects.create(name="National College of Science and Technology")
    if request.method == "POST":
        form = CollegeProfileForm(request.POST, request.FILES, instance=college)
        if form.is_valid():
            form.save()
            messages.success(request, "College profile updated successfully.")
            return redirect("settings_app:college")
    else:
        form = CollegeProfileForm(instance=college)
    return render(request, "settings/college_profile.html", {"form": form, "college": college})


@login_required
def admin_profile(request):
    try:
        profile = request.user.profile
    except Exception:
        from apps.accounts.models import UserProfile

        profile = UserProfile.objects.create(user=request.user, role=UserProfile.ROLE_SUPER_ADMIN if request.user.is_superuser else UserProfile.ROLE_RECEPTIONIST)
    if request.method == "POST":
        user_form = AdminUserForm(request.POST, instance=request.user)
        profile_form = AdminProfileForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Admin profile updated successfully.")
            return redirect("settings_app:profile")
    else:
        user_form = AdminUserForm(instance=request.user)
        profile_form = AdminProfileForm(instance=profile)
    assigned_college = profile.college
    effective_college = assigned_college or get_user_college(request.user)
    display_college = effective_college.name if effective_college else "All Colleges"
    return render(
        request,
        "settings/admin_profile.html",
        {
            "user_form": user_form,
            "profile_form": profile_form,
            "profile": profile,
            "display_college": display_college,
        },
    )


@login_required
def receipt_settings(request):
    college = get_user_college(request.user)
    setting = get_or_create_college_settings(college)
    if request.method == "POST":
        form = ReceiptSettingsForm(request.POST, instance=setting)
        if form.is_valid():
            form.save()
            messages.success(request, "Receipt settings updated successfully.")
            return redirect("settings_app:receipts")
    else:
        form = ReceiptSettingsForm(instance=setting)
    return render(request, "settings/receipt_settings.html", {"form": form, "setting": setting})


def can_restore_backup(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and profile.role == UserProfile.ROLE_COLLEGE_ADMIN)


@login_required
def backup_restore(request):
    validation_summary = None
    backup_folder = get_backup_root()
    latest_backup = latest_backup_file()
    latest_backup_display = None
    if latest_backup:
        latest_backup_display = {
            "name": latest_backup.name,
            "created_at": timezone.localtime(datetime.fromtimestamp(latest_backup.stat().st_mtime, tz=timezone.get_current_timezone())).strftime("%b %d, %Y %I:%M %p"),
        }
    if request.method == "POST":
        backup_file = request.FILES.get("backup_file")
        if not backup_file:
            messages.error(request, "Please choose a JSON backup file first.")
        elif not backup_file.name.lower().endswith(".json"):
            messages.error(request, "Invalid file type. Please upload a JSON backup file.")
        else:
            try:
                raw_data = backup_file.read().decode("utf-8")
                import json

                data = json.loads(raw_data)
            except (UnicodeDecodeError, json.JSONDecodeError):
                messages.error(request, "The selected file is not a valid JSON backup.")
            else:
                is_system_backup, validation_summary = backup_summary(data, backup_file.name)
                if is_system_backup:
                    token, path = save_restore_upload(raw_data)
                    request.session["restore_backup"] = {
                        "token": token,
                        "path": path,
                        "file_name": backup_file.name,
                        "summary": validation_summary,
                    }
                    messages.success(request, "Backup file validated successfully. Review the restore preview before importing.")
                    return redirect("settings_app:restore_preview")
                else:
                    validation_summary = None
                    messages.warning(request, "This JSON file is valid, but it does not look like a backup from this system.")
    return render(
        request,
        "settings/backup_restore.html",
        {
            "validation_summary": validation_summary,
            "backup_folder": str(backup_folder),
            "latest_backup": latest_backup_display,
        },
    )


def _backup_colleges_for_user(user):
    colleges = College.objects.all()
    profile = getattr(user, "profile", None)
    if not user.is_superuser and profile and profile.college_id:
        colleges = colleges.filter(pk=profile.college_id)
    return colleges


@login_required
@require_POST
def backup_export(request):
    colleges = _backup_colleges_for_user(request.user)
    data = build_backup_data(colleges=colleges)
    filename = f"college_backup_{timezone.localtime().strftime('%Y_%m_%d_%H%M%S')}.json"
    saved_path = write_backup_file(data, filename)
    request.session["latest_backup_path"] = str(saved_path)
    messages.success(request, f"Backup created successfully: {filename}")
    return redirect("settings_app:backup")


@login_required
def backup_download_latest(request):
    latest_backup = latest_backup_file()
    if not latest_backup:
        messages.warning(request, "No backup file found. Create a backup first.")
        return redirect("settings_app:backup")
    return FileResponse(open(latest_backup, "rb"), as_attachment=True, filename=latest_backup.name, content_type="application/json")


@login_required
@require_POST
def backup_open_folder(request):
    backup_root = get_backup_root()
    try:
        if os.name == "nt":
            os.startfile(str(backup_root))
        else:
            raise OSError("Open backup folder is only supported on Windows in this desktop app.")
    except OSError:
        messages.error(request, f"Could not open backup folder. Please open it manually: {backup_root}")
    else:
        messages.success(request, "Backup folder opened.")
    return redirect("settings_app:backup")


@login_required
def restore_preview(request):
    restore_session = request.session.get("restore_backup")
    if not restore_session:
        messages.error(request, "Please validate a backup file before opening restore preview.")
        return redirect("settings_app:backup")
    return render(request, "settings/restore_preview.html", {"summary": restore_session.get("summary")})


@login_required
@require_POST
def restore_import(request):
    if not can_restore_backup(request.user):
        messages.error(request, "Only superusers or college admins can restore backups.")
        return redirect("settings_app:backup")
    restore_session = request.session.get("restore_backup")
    if not restore_session:
        messages.error(request, "Please validate a backup file before restoring.")
        return redirect("settings_app:backup")
    if request.POST.get("confirmation") != "RESTORE":
        messages.error(request, "Type RESTORE exactly to continue.")
        return redirect("settings_app:restore_preview")

    mode = request.POST.get("restore_mode") or "merge"
    if mode not in {"merge", "replace"}:
        messages.error(request, "Invalid restore mode selected.")
        return redirect("settings_app:restore_preview")

    path = restore_session.get("path")
    try:
        import json

        with open(path, "r", encoding="utf-8") as backup_handle:
            payload = json.load(backup_handle)
    except (OSError, json.JSONDecodeError):
        messages.error(request, "The validated backup file is no longer available. Please upload it again.")
        request.session.pop("restore_backup", None)
        return redirect("settings_app:backup")

    pre_restore_path = create_pre_restore_backup()
    try:
        result = restore_backup(payload, mode=mode)
    except Exception as exc:
        messages.error(request, f"Restore failed and database changes were rolled back. Pre-restore backup kept: {pre_restore_path}")
        return render(
            request,
            "settings/restore_result.html",
            {
                "failed": True,
                "error": str(exc),
                "pre_restore_path": pre_restore_path,
            },
        )

    remove_restore_upload(path)
    request.session.pop("restore_backup", None)
    if result["warnings"]:
        messages.warning(request, "Restore completed with warnings.")
    else:
        messages.success(request, "Restore completed successfully.")
    sections = ["colleges", "settings", "courses", "batches", "students", "fee_structures", "payments", "receipts", "attendance"]
    result_rows = [
        {
            "label": section.replace("_", " ").title(),
            "created": result[section]["created"],
            "updated": result[section]["updated"],
            "skipped": result[section]["skipped"],
        }
        for section in sections
    ]
    return render(
        request,
        "settings/restore_result.html",
        {
            "result": result,
            "result_rows": result_rows,
            "mode": mode,
            "pre_restore_path": pre_restore_path,
        },
    )


@login_required
def system_info(request):
    college = get_user_college(request.user)
    filters = {"college": college} if college else {}
    profile = getattr(request.user, "profile", None)
    info = {
        "App Name": college.name if college else "National College of Science and Technology",
        "College Name": college.name if college else "-",
        "Database": "PostgreSQL",
        "Django Version": django.get_version(),
        "Python Version": platform.python_version(),
        "Total Students": Student.objects.filter(**filters).count(),
        "Total Courses": Course.objects.filter(**filters).count(),
        "Total Batches": Batch.objects.filter(**filters).count(),
        "Total Payments": Payment.objects.filter(**filters).count(),
        "Total Receipts": Receipt.objects.filter(**filters).count(),
        "Total Attendance Records": Attendance.objects.filter(**filters).count(),
        "Current Logged-in User": request.user.get_username(),
        "Current User Role": profile.get_role_display() if profile else "-",
    }
    return render(request, "settings/system_info.html", {"info": info})
