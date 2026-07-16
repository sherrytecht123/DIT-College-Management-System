from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("receipt_no", "student", "college", "paid_amount", "payment_date", "payment_method", "received_by")
    search_fields = ("receipt_no", "student__full_name", "student__father_name", "student__roll_no", "student__phone", "student__cnic")
    list_filter = ("payment_method", "payment_date", "college")
    ordering = ("-payment_date", "-created_at")
    readonly_fields = ("receipt_no",)
