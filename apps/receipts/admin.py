from django.contrib import admin

from .models import Receipt


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "payment", "college", "generated_at")
    search_fields = (
        "receipt_number",
        "payment__receipt_no",
        "payment__student__full_name",
        "payment__student__father_name",
        "payment__student__roll_no",
        "payment__student__phone",
        "payment__student__cnic",
    )
    list_filter = ("college", "generated_at")
    ordering = ("-generated_at",)
    readonly_fields = ("receipt_number", "generated_at")
