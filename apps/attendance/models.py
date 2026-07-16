from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import CollegeScopedModel


class Attendance(CollegeScopedModel):
    STATUS_PRESENT = "present"
    STATUS_ABSENT = "absent"
    STATUS_LEAVE = "leave"

    STATUS_CHOICES = [
        (STATUS_PRESENT, "Present"),
        (STATUS_ABSENT, "Absent"),
        (STATUS_LEAVE, "Leave"),
    ]

    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="attendance_records")
    batch = models.ForeignKey("batches.Batch", on_delete=models.PROTECT, related_name="attendance_records")
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PRESENT)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["student", "date"], name="unique_attendance_per_student_date"),
        ]
        indexes = [
            models.Index(fields=["college"]),
            models.Index(fields=["student"]),
            models.Index(fields=["batch"]),
            models.Index(fields=["date"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.student} - {self.date} - {self.status}"

    def clean(self):
        errors = {}
        if self.student_id and self.college_id and self.student.college_id != self.college_id:
            errors["student"] = "Student must belong to the selected college."
        if self.batch_id and self.college_id and self.batch.college_id != self.college_id:
            errors["batch"] = "Batch must belong to the selected college."
        if self.student_id and self.batch_id and self.student.batch_id != self.batch_id:
            errors["batch"] = "Batch should match the student's assigned batch."
        if errors:
            raise ValidationError(errors)
