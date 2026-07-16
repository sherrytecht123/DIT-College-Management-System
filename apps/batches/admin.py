from django.contrib import admin

from .models import Batch


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ("name", "college", "course", "timing", "start_date", "end_date", "status")
    search_fields = ("name", "course__name")
    list_filter = ("status", "college", "course")
    ordering = ("-start_date",)
