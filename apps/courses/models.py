from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import CollegeScopedModel


class Course(CollegeScopedModel):
    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_FUTURE = "future"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
        (STATUS_FUTURE, "Future"),
    ]

    name = models.CharField(max_length=255)
    duration = models.CharField(max_length=100, blank=True)
    total_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["college"]),
            models.Index(fields=["name"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return self.name
