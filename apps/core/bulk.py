from django.contrib import messages
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from apps.accounts.models import UserProfile


def can_bulk_delete(user, *, financial=False):
    if not user.is_authenticated:
        return False
    if financial:
        return user.is_superuser
    if user.is_superuser:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and profile.role == UserProfile.ROLE_COLLEGE_ADMIN)


def selected_ids(request):
    ids = request.POST.getlist("selected_ids")
    if not ids:
        ids = request.POST.get("ids", "").split(",")
    return [value for value in ids if str(value).isdigit()]


def safe_return_url(request, fallback):
    url = request.POST.get("return_url") or request.GET.get("next") or fallback
    if url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}):
        return url
    return fallback


def deny_bulk_delete(request, fallback, *, financial=False):
    message = "Only superusers can bulk delete financial records." if financial else "Only superusers or college admins can bulk delete records."
    messages.error(request, message)
    return redirect(fallback)
