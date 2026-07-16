from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.attendance.models import Attendance
from apps.batches.models import Batch
from apps.colleges.models import College
from apps.courses.models import Course
from apps.payments.models import Payment
from apps.receipts.models import Receipt
from apps.students.models import Student


class Command(BaseCommand):
    help = "Seed initial college, course, batch, student, and payment data."

    @transaction.atomic
    def handle(self, *args, **options):
        college_name = "National College of Science and Technology"
        old_college_name = "DIT " + "College"

        existing_old_college = College.objects.filter(name=old_college_name).first()
        existing_new_college = College.objects.filter(name=college_name).first()
        if existing_old_college and not existing_new_college:
            existing_old_college.name = college_name
            existing_old_college.save(update_fields=["name", "updated_at"])

        college, created = College.objects.get_or_create(
            name=college_name,
            defaults={"status": College.STATUS_ACTIVE},
        )
        if not created and college.status != College.STATUS_ACTIVE:
            college.status = College.STATUS_ACTIVE
            college.save(update_fields=["status", "updated_at"])
        self.stdout.write(self.style.SUCCESS(f"College ready: {college.name}"))

        course_configs = [
            ("DIT 1 Year", Course.STATUS_ACTIVE, "1 Year", Decimal("25000.00")),
            ("DIT 2 Years", Course.STATUS_ACTIVE, "2 Years", Decimal("50000.00")),
            ("Office Automation", Course.STATUS_ACTIVE, "", Decimal("20000.00")),
            ("English Language", Course.STATUS_ACTIVE, "", Decimal("0.00")),
            ("NEBOSH", Course.STATUS_FUTURE, "", Decimal("0.00")),
            ("IOSH", Course.STATUS_FUTURE, "", Decimal("0.00")),
            ("OSHA", Course.STATUS_FUTURE, "", Decimal("0.00")),
        ]
        courses = {}
        for name, status, duration, total_fee in course_configs:
            course, _ = Course.objects.update_or_create(
                college=college,
                name=name,
                defaults={
                    "status": status,
                    "duration": duration,
                    "total_fee": total_fee,
                },
            )
            courses[name] = course
            self.stdout.write(self.style.SUCCESS(f"Course ready: {name}"))

        batch_configs = [
            ("DIT 1 Year - Batch 1", "DIT 1 Year", Batch.STATUS_ACTIVE),
            ("DIT 1 Year - Batch 2", "DIT 1 Year", Batch.STATUS_ACTIVE),
            ("DIT 1 Year - Batch 11", "DIT 1 Year", Batch.STATUS_ACTIVE),
            ("DIT 1 Year - Batch 12", "DIT 1 Year", Batch.STATUS_INACTIVE),
            ("DIT 2 Years - Batch 1", "DIT 2 Years", Batch.STATUS_ACTIVE),
            ("DIT 2 Years - Batch 2", "DIT 2 Years", Batch.STATUS_ACTIVE),
        ]
        batches = {}
        today = timezone.localdate()
        for batch_name, course_name, status in batch_configs:
            batch, _ = Batch.objects.update_or_create(
                college=college,
                name=batch_name,
                defaults={
                    "course": courses[course_name],
                    "start_date": today,
                    "status": status,
                },
            )
            batches[batch_name] = batch
            self.stdout.write(self.style.SUCCESS(f"Batch ready: {batch_name}"))

        student_configs = [
            ("2101", "Ali Raza", Student.GENDER_MALE, "DIT 1 Year", "DIT 1 Year - Batch 1", Decimal("25000.00"), Decimal("15000.00")),
            ("2102", "Sara Khan", Student.GENDER_FEMALE, "DIT 1 Year", "DIT 1 Year - Batch 1", Decimal("25000.00"), Decimal("25000.00")),
            ("2201", "Usman Ahmed", Student.GENDER_MALE, "DIT 2 Years", "DIT 2 Years - Batch 1", Decimal("50000.00"), Decimal("30000.00")),
            ("2202", "Ayesha Noor", Student.GENDER_FEMALE, "DIT 2 Years", "DIT 2 Years - Batch 2", Decimal("50000.00"), Decimal("40000.00")),
            ("2103", "Hasnain Ali", Student.GENDER_MALE, "Office Automation", "DIT 1 Year - Batch 1", Decimal("20000.00"), Decimal("10000.00")),
        ]

        for roll_no, full_name, gender, course_name, batch_name, total_fee, paid_amount in student_configs:
            student, _ = Student.objects.update_or_create(
                college=college,
                roll_no=roll_no,
                defaults={
                    "full_name": full_name,
                    "gender": gender,
                    "course": courses[course_name],
                    "batch": batches[batch_name],
                    "admission_date": today,
                    "total_fee": total_fee,
                    "status": Student.STATUS_ACTIVE,
                },
            )
            self.stdout.write(self.style.SUCCESS(f"Student ready: {student.full_name}"))

            payment, payment_created = Payment.objects.get_or_create(
                college=college,
                student=student,
                remarks="Initial sample payment",
                defaults={
                    "payment_date": today,
                    "paid_amount": paid_amount,
                    "payment_method": Payment.METHOD_CASH,
                },
            )
            if payment_created:
                self.stdout.write(self.style.SUCCESS(f"Payment ready: {payment.receipt_no}"))
            else:
                self.stdout.write(f"Payment already exists for {student.full_name}: {payment.receipt_no}")

            receipt, _ = Receipt.objects.get_or_create(
                college=college,
                payment=payment,
                defaults={"receipt_number": payment.receipt_no},
            )
            self.stdout.write(self.style.SUCCESS(f"Receipt ready: {receipt.receipt_number}"))

        self.stdout.write(self.style.SUCCESS("Initial seed data completed successfully."))
