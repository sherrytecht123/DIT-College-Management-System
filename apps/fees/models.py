from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import CollegeScopedModel


class FeeStructure(CollegeScopedModel):
    course = models.ForeignKey("courses.Course", on_delete=models.PROTECT, related_name="fee_structures")
    batch = models.ForeignKey(
        "batches.Batch",
        on_delete=models.PROTECT,
        related_name="fee_structures",
        null=True,
        blank=True,
        help_text="Required for new fee structures. Kept nullable for old records during migration.",
    )
    admission_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    tuition_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    examination_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    registration_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    other_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["college", "course", "batch"], name="unique_fee_structure_per_college_course_batch"),
        ]
        indexes = [
            models.Index(fields=["college"]),
            models.Index(fields=["course"]),
            models.Index(fields=["batch"]),
        ]

    def __str__(self):
        if self.batch_id:
            return f"{self.college} - {self.course} - {self.batch}"
        return f"{self.college} - {self.course}"

    def clean(self):
        errors = {}
        if self.course_id and self.college_id and self.course.college_id != self.college_id:
            errors["course"] = "Course must belong to the selected college."
        if self.batch_id and self.college_id and self.batch.college_id != self.college_id:
            errors["batch"] = "Batch must belong to the selected college."
        if self.batch_id and self.course_id and self.batch.course_id != self.course_id:
            errors["batch"] = "Batch must belong to the selected course."
        if errors:
            raise ValidationError(errors)
