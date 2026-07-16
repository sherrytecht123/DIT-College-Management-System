from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "college", "role", "phone", "status")
    search_fields = ("user__username", "user__email", "phone")
    list_filter = ("role", "status", "college")
