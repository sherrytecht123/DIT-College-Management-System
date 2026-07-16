from django.contrib import admin

from .models import Course


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name", "college", "duration", "total_fee", "status")
    search_fields = ("name", "duration")
    list_filter = ("status", "college")
    ordering = ("name",)
