from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.utils import timezone

from apps.core.models import CollegeScopedModel


class Payment(CollegeScopedModel):
    METHOD_CASH = "cash"
    METHOD_BANK = "bank"
    METHOD_EASYPAISA = "easypaisa"
    METHOD_JAZZCASH = "jazzcash"
    METHOD_OTHER = "other"

    PAYMENT_METHOD_CHOICES = [
        (METHOD_CASH, "Cash"),
        (METHOD_BANK, "Bank"),
        (METHOD_EASYPAISA, "Easypaisa"),
        (METHOD_JAZZCASH, "JazzCash"),
        (METHOD_OTHER, "Other"),
    ]

    student = models.ForeignKey("students.Student", on_delete=models.PROTECT, related_name="payments")
    receipt_no = models.CharField(max_length=30, blank=True)
    payment_date = models.DateField(default=timezone.localdate)
    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default=METHOD_CASH)
    remarks = models.TextField(blank=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="received_payments",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["-payment_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["college", "receipt_no"], name="unique_payment_receipt_no_per_college"),
        ]
        indexes = [
            models.Index(fields=["college"]),
            models.Index(fields=["student"]),
            models.Index(fields=["receipt_no"]),
            models.Index(fields=["payment_date"]),
            models.Index(fields=["payment_method"]),
        ]

    def save(self, *args, **kwargs):
        if not self.receipt_no:
            with transaction.atomic():
                self.receipt_no = self.generate_receipt_no()
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def generate_receipt_no(self):
        year = (self.payment_date or timezone.localdate()).year
        try:
            receipt_prefix = self.college.settings.receipt_prefix or "NCST"
        except Exception:
            receipt_prefix = "NCST"
        prefix = f"{receipt_prefix}-{year}-"
        latest_payment = (
            Payment.objects.select_for_update()
            .filter(college=self.college, receipt_no__startswith=prefix)
            .order_by("-receipt_no")
            .first()
        )
        if latest_payment:
            next_number = int(latest_payment.receipt_no.split("-")[-1]) + 1
        else:
            next_number = 1
        return f"{prefix}{next_number:06d}"

    def clean(self):
        if self.student_id and self.college_id and self.student.college_id != self.college_id:
            raise ValidationError({"student": "Student must belong to the selected college."})

    def __str__(self):
        return self.receipt_no
