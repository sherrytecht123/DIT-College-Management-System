from django.db import models

from apps.core.models import TimeStampedModel


class CollegeSetting(TimeStampedModel):
    PAPER_A4 = "a4"
    PAPER_HALF = "half"

    PAPER_SIZE_CHOICES = [
        (PAPER_A4, "A4"),
        (PAPER_HALF, "Half Page"),
    ]

    college = models.OneToOneField(
        "colleges.College",
        on_delete=models.CASCADE,
        related_name="settings",
    )
    receipt_prefix = models.CharField(max_length=20, default="NCST")
    receipt_footer_text = models.CharField(max_length=255, default="Thank you for your payment.", blank=True)
    currency_symbol = models.CharField(max_length=10, default="Rs")
    show_logo_on_receipt = models.BooleanField(default=True)
    show_signature_line = models.BooleanField(default=True)
    receipt_paper_size = models.CharField(max_length=20, choices=PAPER_SIZE_CHOICES, default=PAPER_A4)

    def __str__(self):
        return f"Settings - {self.college}"
