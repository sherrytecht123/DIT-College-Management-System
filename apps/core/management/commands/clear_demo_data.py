from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.attendance.models import Attendance
from apps.batches.models import Batch
from apps.courses.models import Course
from apps.fees.models import FeeStructure
from apps.payments.models import Payment
from apps.receipts.models import Receipt
from apps.students.models import Student


class Command(BaseCommand):
    help = "Clear operational demo data while preserving users, college profile, and settings."

    def add_arguments(self, parser):
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Confirm deletion of operational demo data.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show records that would be deleted without deleting them.",
        )

    def handle(self, *args, **options):
        if not options["yes"] and not options["dry_run"]:
            raise CommandError("This command deletes operational data. Re-run with --yes or preview with --dry-run.")

        models = [
            ("attendance records", Attendance),
            ("receipts", Receipt),
            ("payments", Payment),
            ("fee structures", FeeStructure),
            ("students", Student),
            ("batches", Batch),
            ("courses", Course),
        ]

        counts = [(label, model.objects.count()) for label, model in models]
        for label, count in counts:
            self.stdout.write(f"{label}: {count}")

        if options["dry_run"]:
            self.stdout.write(self.style.WARNING("Dry run only. No data was deleted."))
            return

        with transaction.atomic():
            for _label, model in models:
                model.objects.all().delete()

        self.stdout.write(self.style.SUCCESS("Operational demo data cleared successfully."))
        self.stdout.write("Preserved: users, user profiles, college profile, receipt settings, and system settings.")
