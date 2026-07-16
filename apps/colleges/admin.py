from django.contrib import admin

from .models import College


@admin.register(College)
class CollegeAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "status", "created_at")
    search_fields = ("name", "phone", "email")
    list_filter = ("status",)
    ordering = ("name",)
