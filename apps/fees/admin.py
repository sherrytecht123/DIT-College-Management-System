from django.contrib import admin

from .models import FeeStructure


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = (
        "college",
        "course",
        "batch",
        "admission_fee",
        "tuition_fee",
        "examination_fee",
        "registration_fee",
        "other_fee",
    )
    search_fields = ("course__name", "batch__name")
    list_filter = ("college", "course", "batch")
