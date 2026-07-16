from decimal import Decimal
from io import BytesIO

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.db.models.functions import Length
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from apps.attendance.models import Attendance
from apps.batches.models import Batch
from apps.colleges.models import College
from apps.courses.models import Course
from apps.payments.models import Payment
from apps.students.models import Student


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def report_college_name(user):
    college = get_user_college(user) or College.objects.order_by("id").first()
    return college.name if college else "National College of Science and Technology"


def money(value):
    return value or Decimal("0.00")


def scoped_base(user):
    college = get_user_college(user)
    students = Student.objects.select_related("college", "course", "batch")
    payments = Payment.objects.select_related("college", "student", "student__course", "student__batch", "received_by")
    attendance = Attendance.objects.select_related("college", "student", "student__course", "batch")
    courses = Course.objects.select_related("college")
    batches = Batch.objects.select_related("college", "course")
    if college:
        students = students.filter(college=college)
        payments = payments.filter(college=college)
        attendance = attendance.filter(college=college)
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)
    return college, students, payments, attendance, courses, batches


def filter_choices(user):
    college, _students, _payments, _attendance, courses, batches = scoped_base(user)
    students = Student.objects.select_related("course", "batch").order_by(Length("roll_no"), "roll_no", "full_name")
    if college:
        students = students.filter(college=college)
    return {
        "courses": courses.order_by("name"),
        "batches": batches.order_by("course__name", "name"),
        "students": students,
    }


def active_filters(request, mapping):
    labels = []
    for key, label in mapping.items():
        value = request.GET.get(key, "").strip()
        if value:
            labels.append(f"{label}: {value}")
    return labels


def paginate(request, queryset, per_page=25):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def build_excel(title, headers, rows, summary_rows, filename, filters=None, college_name="National College of Science and Technology"):
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append([college_name])
    ws.append(["College Management System"])
    ws.append([title])
    ws.append([f"Generated: {timezone.localtime().strftime('%Y-%m-%d %I:%M %p')}"])
    if filters:
        ws.append(["Filters: " + "; ".join(filters)])
    ws.append([])
    header_row = ws.max_row + 1
    ws.append(headers)
    for row in rows:
        ws.append(row)
    if summary_rows:
        ws.append([])
        ws.append(["Summary"])
        for label, value in summary_rows:
            ws.append([label, value])

    for cell in ws[1]:
        cell.font = Font(bold=True, size=14)
    for cell in ws[header_row]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDEFEA")
    for column in ws.columns:
        max_length = max(len(str(cell.value or "")) for cell in column)
        ws.column_dimensions[get_column_letter(column[0].column)].width = min(max(max_length + 2, 12), 38)

    output = BytesIO()
    wb.save(output)
    response = HttpResponse(
        output.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
def report_dashboard(request):
    cards = [
        ("Student Report", "Filtered student records with fee balances.", "reports:students"),
        ("Fee Collection Report", "Payment collection by date, batch, course, and method.", "reports:fees"),
        ("Due Balance Report", "Students with pending balances and totals.", "reports:dues"),
        ("Attendance Report", "Attendance records and present/absent summary.", "reports:attendance"),
        ("Batch Report", "Batch totals, student counts, fees, paid, and balance.", "reports:batches"),
        ("Course Report", "Course totals across batches, students, fees, and balances.", "reports:courses"),
    ]
    return render(request, "reports/report_dashboard.html", {"cards": cards})


def student_queryset(request):
    _college, students, _payments, _attendance, _courses, _batches = scoped_base(request.user)
    q = request.GET.get("q", "").strip()
    course = request.GET.get("course", "").strip()
    batch = request.GET.get("batch", "").strip()
    gender = request.GET.get("gender", "").strip()
    status = request.GET.get("status", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if q:
        students = students.filter(Q(roll_no__icontains=q) | Q(full_name__icontains=q) | Q(father_name__icontains=q) | Q(phone__icontains=q) | Q(cnic__icontains=q))
    if course:
        students = students.filter(course_id=course)
    if batch:
        students = students.filter(batch_id=batch)
    if gender:
        students = students.filter(gender=gender)
    if status:
        students = students.filter(status=status)
    if date_from:
        students = students.filter(admission_date__gte=date_from)
    if date_to:
        students = students.filter(admission_date__lte=date_to)
    return students.order_by(Length("roll_no"), "roll_no", "full_name")


def student_rows(students):
    rows = []
    for student in students:
        paid = student.total_paid()
        balance = student.remaining_balance()
        rows.append((student, paid, balance))
    return rows


def student_context(request, print_mode=False):
    students = student_queryset(request)
    page_obj = None if print_mode else paginate(request, students)
    rows = student_rows(students if print_mode else page_obj)
    choices = filter_choices(request.user)
    return {
        "rows": rows,
        "page_obj": page_obj,
        "total_count": students.count(),
        "courses": choices["courses"],
        "batches": choices["batches"],
        "gender_choices": Student.GENDER_CHOICES,
        "status_choices": Student.STATUS_CHOICES,
        "filters": request.GET,
        "filter_labels": active_filters(request, {"q": "Search", "course": "Course", "batch": "Batch", "gender": "Gender", "status": "Status", "date_from": "Admission From", "date_to": "Admission To"}),
    }


@login_required
def student_report(request):
    students = student_queryset(request)
    page_obj = paginate(request, students)
    context = student_context(request)
    context["page_obj"] = page_obj
    context["rows"] = student_rows(page_obj)
    return render(request, "reports/student_report.html", context)


@login_required
def student_report_print(request):
    return render(request, "reports/student_report_print.html", student_context(request, print_mode=True))


@login_required
def student_report_export(request):
    rows = []
    for student, paid, balance in student_rows(student_queryset(request)):
        rows.append([student.roll_no, student.full_name, student.father_name, student.get_gender_display(), student.phone, student.course.name, student.batch.name, student.admission_date, student.total_fee, paid, balance, student.get_status_display()])
    return build_excel("Student Report", ["Roll No", "Student Name", "Father Name", "Gender", "Phone", "Course", "Batch", "Admission Date", "Total Fee", "Paid", "Balance", "Status"], rows, [("Total Students", len(rows))], "student_report.xlsx", college_name=report_college_name(request.user))


def payment_queryset(request):
    _college, _students, payments, _attendance, _courses, _batches = scoped_base(request.user)
    q = request.GET.get("q", "").strip()
    course = request.GET.get("course", "").strip()
    batch = request.GET.get("batch", "").strip()
    student = request.GET.get("student", "").strip()
    method = request.GET.get("payment_method", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if q:
        payments = payments.filter(Q(receipt_no__icontains=q) | Q(student__full_name__icontains=q) | Q(student__father_name__icontains=q) | Q(student__roll_no__icontains=q))
    if course:
        payments = payments.filter(student__course_id=course)
    if batch:
        payments = payments.filter(student__batch_id=batch)
    if student:
        payments = payments.filter(student_id=student)
    if method:
        payments = payments.filter(payment_method=method)
    if date_from:
        payments = payments.filter(payment_date__gte=date_from)
    if date_to:
        payments = payments.filter(payment_date__lte=date_to)
    return payments.order_by("-payment_date", "-created_at")


def payment_summary(payments):
    return {
        "total": money(payments.aggregate(total=Sum("paid_amount"))["total"]),
        "cash": money(payments.filter(payment_method=Payment.METHOD_CASH).aggregate(total=Sum("paid_amount"))["total"]),
        "bank": money(payments.filter(payment_method=Payment.METHOD_BANK).aggregate(total=Sum("paid_amount"))["total"]),
        "easypaisa": money(payments.filter(payment_method=Payment.METHOD_EASYPAISA).aggregate(total=Sum("paid_amount"))["total"]),
        "jazzcash": money(payments.filter(payment_method=Payment.METHOD_JAZZCASH).aggregate(total=Sum("paid_amount"))["total"]),
        "other": money(payments.filter(payment_method=Payment.METHOD_OTHER).aggregate(total=Sum("paid_amount"))["total"]),
    }


def fee_context(request, print_mode=False):
    payments = payment_queryset(request)
    choices = filter_choices(request.user)
    page_obj = None if print_mode else paginate(request, payments)
    return {
        "payments": payments if print_mode else page_obj,
        "page_obj": page_obj,
        "summary": payment_summary(payments),
        "courses": choices["courses"],
        "batches": choices["batches"],
        "students": choices["students"],
        "method_choices": Payment.PAYMENT_METHOD_CHOICES,
        "filters": request.GET,
        "filter_labels": active_filters(request, {"q": "Search", "course": "Course", "batch": "Batch", "student": "Student", "payment_method": "Method", "date_from": "From", "date_to": "To"}),
    }


@login_required
def fee_report(request):
    return render(request, "reports/fee_report.html", fee_context(request))


@login_required
def fee_report_print(request):
    return render(request, "reports/fee_report_print.html", fee_context(request, print_mode=True))


@login_required
def fee_report_export(request):
    payments = payment_queryset(request)
    rows = [[p.receipt_no, p.payment_date, p.student.roll_no, p.student.full_name, p.student.course.name, p.student.batch.name, p.paid_amount, p.get_payment_method_display(), str(p.received_by or ""), p.remarks] for p in payments]
    summary = payment_summary(payments)
    summary_rows = [("Total Collection", summary["total"]), ("Cash Collection", summary["cash"]), ("Bank Collection", summary["bank"]), ("Easypaisa Collection", summary["easypaisa"]), ("JazzCash Collection", summary["jazzcash"]), ("Other Collection", summary["other"])]
    return build_excel("Fee Collection Report", ["Receipt No", "Payment Date", "Roll No", "Student Name", "Course", "Batch", "Paid Amount", "Payment Method", "Received By", "Remarks"], rows, summary_rows, "fee_collection_report.xlsx", college_name=report_college_name(request.user))


def due_queryset(request):
    students = student_queryset(request)
    due_rows = [(student, student.total_paid(), student.remaining_balance()) for student in students]
    return [row for row in due_rows if row[2] > 0]


def due_context(request, print_mode=False):
    rows = due_queryset(request)
    page_rows = rows if print_mode else Paginator(rows, 25).get_page(request.GET.get("page"))
    choices = filter_choices(request.user)
    summary = {
        "count": len(rows),
        "total_fee": sum((row[0].total_fee for row in rows), Decimal("0.00")),
        "total_paid": sum((row[1] for row in rows), Decimal("0.00")),
        "total_balance": sum((row[2] for row in rows), Decimal("0.00")),
    }
    return {"rows": page_rows, "page_obj": None if print_mode else page_rows, "summary": summary, "courses": choices["courses"], "batches": choices["batches"], "status_choices": Student.STATUS_CHOICES, "filters": request.GET}


@login_required
def due_report(request):
    return render(request, "reports/due_report.html", due_context(request))


@login_required
def due_report_print(request):
    return render(request, "reports/due_report_print.html", due_context(request, print_mode=True))


@login_required
def due_report_export(request):
    rows_data = [[s.roll_no, s.full_name, s.father_name, s.course.name, s.batch.name, s.total_fee, paid, balance, s.get_status_display()] for s, paid, balance in due_queryset(request)]
    summary = due_context(request, print_mode=True)["summary"]
    return build_excel("Due Balance Report", ["Roll No", "Student Name", "Father Name", "Course", "Batch", "Total Fee", "Paid", "Remaining Balance", "Status"], rows_data, [("Total Students With Dues", summary["count"]), ("Total Fee", summary["total_fee"]), ("Total Paid", summary["total_paid"]), ("Total Remaining Balance", summary["total_balance"])], "due_balance_report.xlsx", college_name=report_college_name(request.user))


def attendance_queryset(request):
    _college, _students, _payments, attendance, _courses, _batches = scoped_base(request.user)
    course = request.GET.get("course", "").strip()
    batch = request.GET.get("batch", "").strip()
    student = request.GET.get("student", "").strip()
    status = request.GET.get("status", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if course:
        attendance = attendance.filter(student__course_id=course)
    if batch:
        attendance = attendance.filter(batch_id=batch)
    if student:
        attendance = attendance.filter(student_id=student)
    if status:
        attendance = attendance.filter(status=status)
    if date_from:
        attendance = attendance.filter(date__gte=date_from)
    if date_to:
        attendance = attendance.filter(date__lte=date_to)
    return attendance.order_by("-date", "student__roll_no", "student__full_name")


def attendance_summary(records):
    present = records.filter(status=Attendance.STATUS_PRESENT).count()
    absent = records.filter(status=Attendance.STATUS_ABSENT).count()
    leave = records.filter(status=Attendance.STATUS_LEAVE).count()
    total = present + absent + leave
    return {"total": total, "present": present, "absent": absent, "leave": leave, "percentage": round((present / total) * 100, 1) if total else 0}


def attendance_report_context(request, print_mode=False):
    records = attendance_queryset(request)
    choices = filter_choices(request.user)
    page_obj = None if print_mode else paginate(request, records)
    return {"records": records if print_mode else page_obj, "page_obj": page_obj, "summary": attendance_summary(records), "courses": choices["courses"], "batches": choices["batches"], "students": choices["students"], "status_choices": Attendance.STATUS_CHOICES, "filters": request.GET}


@login_required
def attendance_report(request):
    return render(request, "reports/attendance_report.html", attendance_report_context(request))


@login_required
def attendance_report_print(request):
    return render(request, "reports/attendance_report_print.html", attendance_report_context(request, print_mode=True))


@login_required
def attendance_report_export(request):
    records = attendance_queryset(request)
    rows = [[r.date, r.student.roll_no, r.student.full_name, r.student.course.name, r.batch.name, r.get_status_display(), r.remarks] for r in records]
    summary = attendance_summary(records)
    return build_excel("Attendance Report", ["Date", "Roll No", "Student Name", "Course", "Batch", "Status", "Remarks"], rows, [("Total Records", summary["total"]), ("Present Count", summary["present"]), ("Absent Count", summary["absent"]), ("Leave Count", summary["leave"]), ("Attendance Percentage", f"{summary['percentage']}%")], "attendance_report.xlsx", college_name=report_college_name(request.user))


def batch_queryset(request):
    _college, _students, _payments, _attendance, courses, batches = scoped_base(request.user)
    course = request.GET.get("course", "").strip()
    status = request.GET.get("status", "").strip()
    if course:
        batches = batches.filter(course_id=course)
    if status:
        batches = batches.filter(status=status)
    return batches.annotate(total_students=Count("students", distinct=True)).order_by("course__name", "name")


def batch_rows(batches):
    rows = []
    for batch in batches:
        students = batch.students.all()
        total_fee = money(students.aggregate(total=Sum("total_fee"))["total"])
        total_paid = money(Payment.objects.filter(student__batch=batch).aggregate(total=Sum("paid_amount"))["total"])
        rows.append((batch, total_fee, total_paid, total_fee - total_paid))
    return rows


def batch_report_context(request, print_mode=False):
    batches = batch_queryset(request)
    choices = filter_choices(request.user)
    rows = batch_rows(batches)
    page_rows = rows if print_mode else Paginator(rows, 25).get_page(request.GET.get("page"))
    return {"rows": page_rows, "page_obj": None if print_mode else page_rows, "courses": choices["courses"], "status_choices": Batch.STATUS_CHOICES, "filters": request.GET}


@login_required
def batch_report(request):
    return render(request, "reports/batch_report.html", batch_report_context(request))


@login_required
def batch_report_print(request):
    return render(request, "reports/batch_report_print.html", batch_report_context(request, print_mode=True))


@login_required
def batch_report_export(request):
    rows = [[b.name, b.course.name, b.start_date, b.end_date, b.timing, b.get_status_display(), b.total_students, total_fee, total_paid, balance] for b, total_fee, total_paid, balance in batch_rows(batch_queryset(request))]
    return build_excel("Batch Report", ["Batch Name", "Course", "Start Date", "End Date", "Timing", "Status", "Total Students", "Total Fee", "Total Paid", "Total Balance"], rows, [], "batch_report.xlsx", college_name=report_college_name(request.user))


def course_queryset(request):
    _college, _students, _payments, _attendance, courses, _batches = scoped_base(request.user)
    status = request.GET.get("status", "").strip()
    if status:
        courses = courses.filter(status=status)
    return courses.annotate(total_batches=Count("batches", distinct=True), total_students=Count("students", distinct=True)).order_by("name")


def course_rows(courses):
    rows = []
    for course in courses:
        students = course.students.all()
        total_received = money(Payment.objects.filter(student__course=course).aggregate(total=Sum("paid_amount"))["total"])
        total_fee = money(students.aggregate(total=Sum("total_fee"))["total"])
        rows.append((course, total_received, total_fee - total_received))
    return rows


def course_report_context(request, print_mode=False):
    courses = course_queryset(request)
    rows = course_rows(courses)
    page_rows = rows if print_mode else Paginator(rows, 25).get_page(request.GET.get("page"))
    return {"rows": page_rows, "page_obj": None if print_mode else page_rows, "status_choices": Course.STATUS_CHOICES, "filters": request.GET}


@login_required
def course_report(request):
    return render(request, "reports/course_report.html", course_report_context(request))


@login_required
def course_report_print(request):
    return render(request, "reports/course_report_print.html", course_report_context(request, print_mode=True))


@login_required
def course_report_export(request):
    rows = [[c.name, c.duration, c.total_fee, c.get_status_display(), c.total_batches, c.total_students, received, balance] for c, received, balance in course_rows(course_queryset(request))]
    return build_excel("Course Report", ["Course Name", "Duration", "Total Fee", "Status", "Total Batches", "Total Students", "Total Received", "Total Balance"], rows, [], "course_report.xlsx", college_name=report_college_name(request.user))
