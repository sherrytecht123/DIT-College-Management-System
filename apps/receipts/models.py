from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import CollegeScopedModel


class Receipt(CollegeScopedModel):
    payment = models.OneToOneField("payments.Payment", on_delete=models.PROTECT, related_name="receipt")
    receipt_number = models.CharField(max_length=30)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-generated_at"]
        constraints = [
            models.UniqueConstraint(fields=["college", "receipt_number"], name="unique_receipt_number_per_college"),
        ]
        indexes = [
            models.Index(fields=["college"]),
            models.Index(fields=["receipt_number"]),
            models.Index(fields=["generated_at"]),
        ]

    def save(self, *args, **kwargs):
        if self.payment:
            self.receipt_number = self.payment.receipt_no
        return super().save(*args, **kwargs)

    def clean(self):
        if self.payment_id and self.college_id and self.payment.college_id != self.college_id:
            raise ValidationError({"payment": "Payment must belong to the selected college."})

    def __str__(self):
        return self.receipt_number
