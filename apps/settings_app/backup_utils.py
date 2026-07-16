import json
import os
import secrets
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from apps.attendance.models import Attendance
from apps.batches.models import Batch
from apps.colleges.models import College
from apps.courses.models import Course
from apps.fees.models import FeeStructure
from apps.payments.models import Payment
from apps.receipts.models import Receipt
from apps.students.models import Student

from .models import CollegeSetting


APP_BACKUP_NAME = "National College of Science and Technology College Management System"
BACKUP_VERSION = "1.0"
DATA_SECTIONS = [
    "colleges",
    "courses",
    "batches",
    "students",
    "fee_structures",
    "payments",
    "receipts",
    "attendance",
    "settings",
]
OPERATIONAL_MODELS = [Attendance, Receipt, Payment, FeeStructure, Student, Batch, Course]


def get_backup_root():
    if getattr(sys, "frozen", False):
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "NationalCollegeManagement" / "backups"
    else:
        root = Path(settings.BASE_DIR) / "backups"
    root.mkdir(parents=True, exist_ok=True)
    return root


def local_backup_dir():
    return get_backup_root()


def write_backup_file(payload, filename):
    path = get_backup_root() / filename
    path.write_text(json.dumps(payload, cls=DjangoJSONEncoder, indent=2), encoding="utf-8")
    return path


def latest_backup_file():
    backup_root = get_backup_root()
    backups = [path for path in backup_root.glob("*.json") if path.is_file()]
    if not backups:
        return None
    return max(backups, key=lambda path: path.stat().st_mtime)


def model_payload(queryset, fields):
    rows = []
    for obj in queryset:
        rows.append({field: getattr(obj, field) for field in fields})
    return rows


def normalize_backup_data(payload):
    if not isinstance(payload, dict):
        return {}
    data = payload.get("data")
    if isinstance(data, dict):
        return data
    return payload


def build_backup_data(colleges=None):
    colleges = colleges if colleges is not None else College.objects.all()
    colleges = colleges.order_by("id")
    data = {
        "colleges": model_payload(
            colleges,
            ["id", "name", "short_name", "subtitle", "address", "phone", "email", "website", "principal_name", "registration_number", "status"],
        ),
        "settings": model_payload(
            CollegeSetting.objects.filter(college__in=colleges),
            ["id", "college_id", "receipt_prefix", "receipt_footer_text", "currency_symbol", "show_logo_on_receipt", "show_signature_line", "receipt_paper_size"],
        ),
        "courses": model_payload(Course.objects.filter(college__in=colleges), ["id", "college_id", "name", "duration", "total_fee", "description", "status"]),
        "batches": model_payload(Batch.objects.filter(college__in=colleges), ["id", "college_id", "course_id", "name", "start_date", "end_date", "timing", "status"]),
        "students": model_payload(
            Student.objects.filter(college__in=colleges),
            ["id", "college_id", "roll_no", "full_name", "father_name", "gender", "phone", "cnic", "address", "course_id", "batch_id", "admission_date", "total_fee", "status"],
        ),
        "fee_structures": model_payload(
            FeeStructure.objects.filter(college__in=colleges),
            ["id", "college_id", "course_id", "batch_id", "admission_fee", "tuition_fee", "examination_fee", "registration_fee", "other_fee"],
        ),
        "payments": model_payload(Payment.objects.filter(college__in=colleges), ["id", "college_id", "student_id", "receipt_no", "payment_date", "paid_amount", "payment_method", "remarks"]),
        "receipts": model_payload(Receipt.objects.filter(college__in=colleges), ["id", "college_id", "payment_id", "receipt_number", "generated_at"]),
        "attendance": model_payload(Attendance.objects.filter(college__in=colleges), ["id", "college_id", "student_id", "batch_id", "date", "status", "remarks"]),
    }
    return {
        "app": APP_BACKUP_NAME,
        "backup_version": BACKUP_VERSION,
        "generated_at": timezone.now(),
        "data": data,
    }


def backup_summary(payload, filename):
    data = normalize_backup_data(payload)
    has_system_shape = isinstance(data, dict) and any(section in data for section in DATA_SECTIONS[:-1])
    generated_at = payload.get("generated_at") if isinstance(payload, dict) else ""
    generated_at_display = generated_at
    parsed_generated_at = parse_datetime(str(generated_at)) if generated_at else None
    if parsed_generated_at:
        generated_at_display = timezone.localtime(parsed_generated_at).strftime("%b %d, %Y %I:%M %p")
    summary = {
        "file_name": filename,
        "generated_at": generated_at,
        "generated_at_display": generated_at_display,
        "backup_version": payload.get("backup_version") if isinstance(payload, dict) else "",
    }
    for section in DATA_SECTIONS:
        summary[section] = len(data.get(section, [])) if isinstance(data.get(section), list) else 0
    summary["missing_sections"] = [section for section in DATA_SECTIONS if section not in data]
    return has_system_shape, summary


def restore_upload_dir():
    path = get_backup_root() / "restore_uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


def pre_restore_dir():
    path = get_backup_root() / "pre_restore"
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_restore_upload(raw_data):
    token = secrets.token_urlsafe(24)
    path = restore_upload_dir() / f"{token}.json"
    path.write_text(raw_data, encoding="utf-8")
    return token, str(path)


def remove_restore_upload(path):
    if not path:
        return
    try:
        upload_path = Path(path).resolve()
        if restore_upload_dir().resolve() in upload_path.parents and upload_path.exists():
            upload_path.unlink()
    except OSError:
        pass


def create_pre_restore_backup(colleges=None):
    payload = build_backup_data(colleges=colleges)
    filename = f"pre_restore_backup_{timezone.localtime().strftime('%Y_%m_%d_%H%M%S')}.json"
    path = pre_restore_dir() / filename
    path.write_text(json.dumps(payload, cls=DjangoJSONEncoder, indent=2), encoding="utf-8")
    return str(path)


def _row_id(row):
    return row.get("id")


def _date(value):
    if not value:
        return None
    if hasattr(value, "year"):
        return value
    return parse_date(str(value))


def _datetime(value):
    if not value:
        return None
    if hasattr(value, "year"):
        return value
    return parse_datetime(str(value))


def _decimal(value, default="0.00"):
    try:
        return Decimal(str(value if value not in (None, "") else default))
    except (InvalidOperation, ValueError):
        return Decimal(default)


def _count_bucket():
    return {"created": 0, "updated": 0, "skipped": 0}


def _track(result, section, created):
    result[section]["created" if created else "updated"] += 1


def _skip(result, section, message):
    result[section]["skipped"] += 1
    result["warnings"].append(message)


def restore_backup(payload, mode="merge"):
    data = normalize_backup_data(payload)
    result = {section: _count_bucket() for section in DATA_SECTIONS}
    result["warnings"] = []
    result["errors"] = []
    maps = defaultdict(dict)

    with transaction.atomic():
        if mode == "replace":
            for model in OPERATIONAL_MODELS:
                model.objects.all().delete()

        for row in data.get("colleges", []):
            name = (row.get("name") or "").strip()
            if not name:
                _skip(result, "colleges", "Skipped a college without a name.")
                continue
            defaults = {
                "short_name": row.get("short_name", ""),
                "subtitle": row.get("subtitle", ""),
                "address": row.get("address", ""),
                "phone": row.get("phone", ""),
                "email": row.get("email", ""),
                "website": row.get("website", ""),
                "principal_name": row.get("principal_name", ""),
                "registration_number": row.get("registration_number", ""),
                "status": row.get("status") or College.STATUS_ACTIVE,
            }
            obj, created = College.objects.update_or_create(name=name, defaults=defaults)
            maps["colleges"][_row_id(row)] = obj
            _track(result, "colleges", created)

        for row in data.get("settings", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            if not college:
                _skip(result, "settings", "Skipped settings because its college was not found.")
                continue
            defaults = {
                "receipt_prefix": row.get("receipt_prefix") or "NCST",
                "receipt_footer_text": row.get("receipt_footer_text", ""),
                "currency_symbol": row.get("currency_symbol") or "Rs",
                "show_logo_on_receipt": bool(row.get("show_logo_on_receipt", True)),
                "show_signature_line": bool(row.get("show_signature_line", True)),
                "receipt_paper_size": row.get("receipt_paper_size") or CollegeSetting.PAPER_A4,
            }
            obj, created = CollegeSetting.objects.update_or_create(college=college, defaults=defaults)
            maps["settings"][_row_id(row)] = obj
            _track(result, "settings", created)

        for row in data.get("courses", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            name = (row.get("name") or "").strip()
            if not college or not name:
                _skip(result, "courses", f"Skipped course {name or '(no name)'} because college or name was missing.")
                continue
            defaults = {
                "duration": row.get("duration", ""),
                "total_fee": _decimal(row.get("total_fee")),
                "description": row.get("description", ""),
                "status": row.get("status") or Course.STATUS_ACTIVE,
            }
            obj, created = Course.objects.update_or_create(college=college, name=name, defaults=defaults)
            maps["courses"][_row_id(row)] = obj
            _track(result, "courses", created)

        for row in data.get("batches", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            course = maps["courses"].get(row.get("course_id")) or Course.objects.filter(id=row.get("course_id")).first()
            name = (row.get("name") or "").strip()
            if not college or not course or not name:
                _skip(result, "batches", f"Skipped batch {name or '(no name)'} because college, course, or name was missing.")
                continue
            defaults = {
                "start_date": _date(row.get("start_date")),
                "end_date": _date(row.get("end_date")),
                "timing": row.get("timing", ""),
                "status": row.get("status") or Batch.STATUS_ACTIVE,
            }
            obj, created = Batch.objects.update_or_create(college=college, course=course, name=name, defaults=defaults)
            maps["batches"][_row_id(row)] = obj
            _track(result, "batches", created)

        for row in data.get("students", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            course = maps["courses"].get(row.get("course_id")) or Course.objects.filter(id=row.get("course_id")).first()
            batch = maps["batches"].get(row.get("batch_id")) or Batch.objects.filter(id=row.get("batch_id")).first()
            roll_no = (row.get("roll_no") or "").strip()
            if not college or not course or not batch or not roll_no:
                _skip(result, "students", f"Skipped student {row.get('full_name') or roll_no or '(unknown)'} because college, course, batch, or roll no was missing.")
                continue
            defaults = {
                "full_name": row.get("full_name", ""),
                "father_name": row.get("father_name", ""),
                "gender": row.get("gender") or Student.GENDER_MALE,
                "phone": row.get("phone", ""),
                "cnic": row.get("cnic", ""),
                "address": row.get("address", ""),
                "course": course,
                "batch": batch,
                "admission_date": _date(row.get("admission_date")),
                "total_fee": _decimal(row.get("total_fee")),
                "status": row.get("status") or Student.STATUS_ACTIVE,
            }
            obj, created = Student.objects.update_or_create(college=college, roll_no=roll_no, defaults=defaults)
            maps["students"][_row_id(row)] = obj
            _track(result, "students", created)

        for row in data.get("fee_structures", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            course = maps["courses"].get(row.get("course_id")) or Course.objects.filter(id=row.get("course_id")).first()
            batch = maps["batches"].get(row.get("batch_id")) if row.get("batch_id") else None
            if row.get("batch_id") and not batch:
                batch = Batch.objects.filter(id=row.get("batch_id")).first()
            if not college or not course:
                _skip(result, "fee_structures", "Skipped a fee structure because college or course was missing.")
                continue
            defaults = {
                "admission_fee": _decimal(row.get("admission_fee")),
                "tuition_fee": _decimal(row.get("tuition_fee")),
                "examination_fee": _decimal(row.get("examination_fee")),
                "registration_fee": _decimal(row.get("registration_fee")),
                "other_fee": _decimal(row.get("other_fee")),
            }
            obj, created = FeeStructure.objects.update_or_create(college=college, course=course, batch=batch, defaults=defaults)
            maps["fee_structures"][_row_id(row)] = obj
            _track(result, "fee_structures", created)

        for row in data.get("payments", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            student = maps["students"].get(row.get("student_id")) or Student.objects.filter(id=row.get("student_id")).first()
            receipt_no = (row.get("receipt_no") or "").strip()
            if not college or not student or not receipt_no:
                _skip(result, "payments", f"Skipped payment {receipt_no or '(no receipt no)'} because college, student, or receipt no was missing.")
                continue
            defaults = {
                "student": student,
                "payment_date": _date(row.get("payment_date")) or timezone.localdate(),
                "paid_amount": _decimal(row.get("paid_amount"), "0.01"),
                "payment_method": row.get("payment_method") or Payment.METHOD_CASH,
                "remarks": row.get("remarks", ""),
            }
            obj, created = Payment.objects.update_or_create(college=college, receipt_no=receipt_no, defaults=defaults)
            maps["payments"][_row_id(row)] = obj
            _track(result, "payments", created)

        for row in data.get("receipts", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            payment = maps["payments"].get(row.get("payment_id")) or Payment.objects.filter(id=row.get("payment_id")).first()
            receipt_number = (row.get("receipt_number") or "").strip()
            if not college or not payment:
                _skip(result, "receipts", f"Skipped receipt {receipt_number or '(unknown)'} because college or payment was missing.")
                continue
            receipt_number = receipt_number or payment.receipt_no
            obj = Receipt.objects.filter(college=college, receipt_number=receipt_number).first() or Receipt.objects.filter(payment=payment).first()
            created = obj is None
            if created:
                obj = Receipt(college=college, payment=payment, receipt_number=receipt_number)
            else:
                obj.payment = payment
            obj.save()
            if _datetime(row.get("generated_at")):
                Receipt.objects.filter(pk=obj.pk).update(generated_at=_datetime(row.get("generated_at")))
            maps["receipts"][_row_id(row)] = obj
            _track(result, "receipts", created)

        for row in data.get("attendance", []):
            college = maps["colleges"].get(row.get("college_id")) or College.objects.filter(id=row.get("college_id")).first()
            student = maps["students"].get(row.get("student_id")) or Student.objects.filter(id=row.get("student_id")).first()
            batch = maps["batches"].get(row.get("batch_id")) or Batch.objects.filter(id=row.get("batch_id")).first()
            date = _date(row.get("date"))
            if not college or not student or not batch or not date:
                _skip(result, "attendance", "Skipped an attendance record because college, student, batch, or date was missing.")
                continue
            defaults = {
                "college": college,
                "batch": batch,
                "status": row.get("status") or Attendance.STATUS_PRESENT,
                "remarks": row.get("remarks", ""),
            }
            obj, created = Attendance.objects.update_or_create(student=student, date=date, defaults=defaults)
            maps["attendance"][_row_id(row)] = obj
            _track(result, "attendance", created)

    return result
