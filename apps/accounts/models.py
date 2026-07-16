from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class UserProfile(TimeStampedModel):
    ROLE_SUPER_ADMIN = "super_admin"
    ROLE_COLLEGE_ADMIN = "college_admin"
    ROLE_ACCOUNTANT = "accountant"
    ROLE_TEACHER = "teacher"
    ROLE_RECEPTIONIST = "receptionist"

    ROLE_CHOICES = [
        (ROLE_SUPER_ADMIN, "Super Admin"),
        (ROLE_COLLEGE_ADMIN, "College Admin"),
        (ROLE_ACCOUNTANT, "Accountant"),
        (ROLE_TEACHER, "Teacher"),
        (ROLE_RECEPTIONIST, "Receptionist"),
    ]

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    college = models.ForeignKey(
        "colleges.College",
        on_delete=models.PROTECT,
        related_name="user_profiles",
        null=True,
        blank=True,
        help_text="Set for college-level users in the future SaaS version.",
    )
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default=ROLE_RECEPTIONIST)
    phone = models.CharField(max_length=30, blank=True)
    profile_image = models.ImageField(upload_to="profile_images/", blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)

    class Meta:
        indexes = [
            models.Index(fields=["college"]),
            models.Index(fields=["role"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return self.user.get_username()
