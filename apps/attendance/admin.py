from django.contrib import admin

from .models import Attendance


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("student", "batch", "date", "status", "college")
    search_fields = ("student__full_name", "student__father_name", "student__roll_no", "student__phone", "student__cnic")
    list_filter = ("status", "date", "college", "batch")
    ordering = ("-date",)
