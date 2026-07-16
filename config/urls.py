from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, re_path
from django.views.static import serve


urlpatterns = [
    path("admin/", admin.site.urls),
    path("students/", include("apps.students.urls")),
    path("courses/", include("apps.courses.urls")),
    path("batches/", include("apps.batches.urls")),
    path("fees/", include("apps.fees.urls")),
    path("payments/", include("apps.payments.urls")),
    path("receipts/", include("apps.receipts.urls")),
    path("attendance/", include("apps.attendance.urls")),
    path("reports/", include("apps.reports.urls")),
    path("settings/", include("apps.settings_app.urls")),
    path("", include("apps.core.urls")),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="auth/login.html"),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
]

urlpatterns += [
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
