from django.contrib import admin

from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "roll_no",
        "full_name",
        "gender",
        "course",
        "batch",
        "total_fee",
        "total_paid_display",
        "remaining_balance_display",
        "status",
    )
    search_fields = ("roll_no", "full_name", "father_name", "phone", "cnic")
    list_filter = ("gender", "status", "college", "course", "batch")
    ordering = ("roll_no",)
    readonly_fields = ("total_paid_display", "remaining_balance_display")

    @admin.display(description="Total Paid")
    def total_paid_display(self, obj):
        return obj.total_paid()

    @admin.display(description="Remaining Balance")
    def remaining_balance_display(self, obj):
        return obj.remaining_balance()
