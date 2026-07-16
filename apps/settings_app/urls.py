from django.contrib.auth import views as auth_views
from django.urls import path

from .forms import StyledPasswordChangeForm
from . import views


app_name = "settings_app"

urlpatterns = [
    path("", views.settings_dashboard, name="dashboard"),
    path("college/", views.college_profile, name="college"),
    path("profile/", views.admin_profile, name="profile"),
    path("receipts/", views.receipt_settings, name="receipts"),
    path("backup/", views.backup_restore, name="backup"),
    path("backup/export/", views.backup_export, name="backup_export"),
    path("backup/download-latest/", views.backup_download_latest, name="backup_download_latest"),
    path("backup/open-folder/", views.backup_open_folder, name="backup_open_folder"),
    path("backup/restore-preview/", views.restore_preview, name="restore_preview"),
    path("backup/restore-import/", views.restore_import, name="restore_import"),
    path("system/", views.system_info, name="system"),
    path(
        "change-password/",
        auth_views.PasswordChangeView.as_view(
            form_class=StyledPasswordChangeForm,
            template_name="settings/change_password.html",
            success_url="/settings/profile/",
        ),
        name="change_password",
    ),
]
