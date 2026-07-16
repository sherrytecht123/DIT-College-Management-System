from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum

from apps.core.models import CollegeScopedModel


class Student(CollegeScopedModel):
    GENDER_MALE = "male"
    GENDER_FEMALE = "female"
    GENDER_OTHER = "other"

    GENDER_CHOICES = [
        (GENDER_MALE, "Male"),
        (GENDER_FEMALE, "Female"),
        (GENDER_OTHER, "Other"),
    ]

    STATUS_ACTIVE = "active"
    STATUS_COMPLETED = "completed"
    STATUS_DROPPED = "dropped"
    STATUS_INACTIVE = "inactive"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_DROPPED, "Dropped"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    roll_no = models.CharField(max_length=50)
    full_name = models.CharField(max_length=255)
    father_name = models.CharField(max_length=255, blank=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES)
    phone = models.CharField(max_length=30, blank=True)
    cnic = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    course = models.ForeignKey("courses.Course", on_delete=models.PROTECT, related_name="students")
    batch = models.ForeignKey("batches.Batch", on_delete=models.PROTECT, related_name="students")
    admission_date = models.DateField(blank=True, null=True)
    total_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    photo = models.ImageField(upload_to="student_photos/", blank=True, null=True)

    class Meta:
        ordering = ["roll_no"]
        constraints = [
            models.UniqueConstraint(fields=["college", "roll_no"], name="unique_student_roll_no_per_college"),
        ]
        indexes = [
            models.Index(fields=["college"]),
            models.Index(fields=["roll_no"]),
            models.Index(fields=["course"]),
            models.Index(fields=["batch"]),
            models.Index(fields=["status"]),
        ]

    def total_paid(self):
        total = self.payments.aggregate(total=Sum("paid_amount"))["total"]
        return total or Decimal("0.00")

    def remaining_balance(self):
        return self.total_fee - self.total_paid()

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

    def __str__(self):
        return f"{self.roll_no} - {self.full_name}"
