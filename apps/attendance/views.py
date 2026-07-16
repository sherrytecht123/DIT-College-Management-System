from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.batches.models import Batch
from apps.core.bulk import can_bulk_delete, deny_bulk_delete, safe_return_url, selected_ids
from apps.courses.models import Course
from apps.students.models import Student

from .forms import AttendanceEditForm, AttendanceSelectionForm, BatchReportForm
from .models import Attendance


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def scoped_attendance(user):
    queryset = Attendance.objects.select_related("college", "student", "student__course", "batch")
    college = get_user_college(user)
    if college:
        queryset = queryset.filter(college=college)
    return queryset, college


def scoped_courses_batches_students(user):
    college = get_user_college(user)
    courses = Course.objects.order_by("name")
    batches = Batch.objects.select_related("course").annotate(student_count=Count("students", distinct=True)).order_by("-start_date", "name")
    students = Student.objects.select_related("course", "batch").order_by("roll_no")
    if college:
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)
        students = students.filter(college=college)
    return courses, batches, students, college


def status_badge_class(status):
    return {
        Attendance.STATUS_PRESENT: "status-present",
        Attendance.STATUS_ABSENT: "status-absent",
        Attendance.STATUS_LEAVE: "status-leave",
    }.get(status, "")


@login_required
def attendance_list(request):
    attendance, college = scoped_attendance(request.user)
    search = request.GET.get("q", "").strip()
    course_id = request.GET.get("course", "").strip()
    batch_id = request.GET.get("batch", "").strip()
    date = request.GET.get("date", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        attendance = attendance.filter(
            Q(student__roll_no__icontains=search)
            | Q(student__full_name__icontains=search)
            | Q(student__father_name__icontains=search)
            | Q(student__phone__icontains=search)
            | Q(student__cnic__icontains=search)
        )
    if course_id:
        attendance = attendance.filter(student__course_id=course_id)
    if batch_id:
        attendance = attendance.filter(batch_id=batch_id)
    if date:
        attendance = attendance.filter(date=date)
    if status:
        attendance = attendance.filter(status=status)

    courses = Course.objects.order_by("name")
    batches = Batch.objects.select_related("course").annotate(student_count=Count("students", distinct=True)).order_by("name")
    if college:
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)

    page_obj = Paginator(attendance.order_by("-date", "student__roll_no"), 12).get_page(request.GET.get("page"))
    return render(
        request,
        "attendance/attendance_list.html",
        {
            "attendance_records": page_obj,
            "page_obj": page_obj,
            "courses": courses,
            "batches": batches,
            "status_choices": Attendance.STATUS_CHOICES,
            "filters": {"q": search, "course": course_id, "batch": batch_id, "date": date, "status": status},
        },
    )


@login_required
def attendance_mark(request):
    college = get_user_college(request.user)
    request_data = request.POST.copy() if request.method == "POST" else request.GET.copy()
    if request_data and not request_data.get("date"):
        request_data["date"] = timezone.localdate().isoformat()

    selection_form = AttendanceSelectionForm(request_data if request_data else None, user_college=college)
    selected_batch = None
    selected_date = timezone.localdate()
    students = Student.objects.none()
    existing_attendance = {}
    empty_message = "Select a course and batch to load students."

    if selection_form.is_valid():
        selected_batch = selection_form.cleaned_data["batch"]
        selected_date = selection_form.cleaned_data["date"]
        students = Student.objects.select_related("course", "batch").filter(batch=selected_batch).order_by("roll_no")
        if college:
            students = students.filter(college=college)
        if not students.exists():
            empty_message = f"No students found in {selected_batch.name}. Add students to this batch first or choose another batch."
        existing_attendance = {
            record.student_id: record
            for record in Attendance.objects.filter(student__in=students, date=selected_date).select_related("student")
        }

    if request.method == "POST" and selection_form.is_valid() and request.POST.get("save_attendance") == "1":
        saved_count = 0
        for student in students:
            status = request.POST.get(f"status_{student.pk}", Attendance.STATUS_PRESENT)
            remarks = request.POST.get(f"remarks_{student.pk}", "").strip()
            if status not in dict(Attendance.STATUS_CHOICES):
                status = Attendance.STATUS_PRESENT
            Attendance.objects.update_or_create(
                student=student,
                date=selected_date,
                defaults={
                    "college": student.college,
                    "batch": student.batch,
                    "status": status,
                    "remarks": remarks,
                },
            )
            saved_count += 1
        messages.success(request, f"Attendance saved for {saved_count} students.")
        return redirect(f"{request.path}?course={selection_form.cleaned_data['course'].pk}&batch={selected_batch.pk}&date={selected_date.isoformat()}")

    rows = []
    for student in students:
        record = existing_attendance.get(student.pk)
        rows.append(
            {
                "student": student,
                "status": record.status if record else Attendance.STATUS_PRESENT,
                "remarks": record.remarks if record else "",
            }
        )

    return render(
        request,
        "attendance/attendance_mark.html",
        {
            "selection_form": selection_form,
            "rows": rows,
            "status_choices": Attendance.STATUS_CHOICES,
            "selected_batch": selected_batch,
            "selected_date": selected_date,
            "selected_date_iso": selected_date.isoformat(),
            "empty_message": empty_message,
        },
    )


@login_required
def attendance_edit(request, pk):
    attendance, _ = scoped_attendance(request.user)
    record = get_object_or_404(attendance, pk=pk)
    if request.method == "POST":
        form = AttendanceEditForm(request.POST, instance=record)
        if form.is_valid():
            form.save()
            messages.success(request, "Attendance record updated successfully.")
            return redirect("attendance:list")
    else:
        form = AttendanceEditForm(instance=record)
    return render(request, "attendance/attendance_form.html", {"form": form, "record": record})


@login_required
def attendance_delete(request, pk):
    attendance, _ = scoped_attendance(request.user)
    record = get_object_or_404(attendance, pk=pk)
    if request.method == "POST":
        record.delete()
        messages.success(request, "Attendance record deleted successfully.")
        return redirect("attendance:list")
    return render(request, "attendance/attendance_confirm_delete.html", {"record": record})


@login_required
def attendance_bulk_delete(request):
    if not can_bulk_delete(request.user):
        return deny_bulk_delete(request, "attendance:list")
    if request.method != "POST":
        return redirect("attendance:list")

    attendance, _ = scoped_attendance(request.user)
    ids = selected_ids(request)
    return_url = safe_return_url(request, "/attendance/")
    selected = list(attendance.filter(pk__in=ids).order_by("-date", "student__roll_no"))
    if not selected:
        messages.warning(request, "Select at least one attendance record.")
        return redirect(return_url)

    if request.POST.get("confirm") == "1":
        deleted = len(selected)
        for record in selected:
            record.delete()
        messages.success(request, f"{deleted} attendance records deleted successfully.")
        return redirect(return_url)

    items = [
        {
            "label": f"{record.date} - {record.student.roll_no} - {record.student.full_name}",
            "detail": f"{record.batch.name} | {record.get_status_display()}",
            "warning": "",
        }
        for record in selected
    ]
    return render(
        request,
        "partials/bulk_confirm_delete.html",
        {
            "module_name": "Attendance Records",
            "active_section": "attendance",
            "items": items,
            "protected_items": [],
            "ids": ",".join(str(record.pk) for record in selected),
            "return_url": return_url,
            "warning_text": "Selected attendance records will be deleted after confirmation.",
        },
    )


@login_required
def batch_report(request):
    courses, batches, students, college = scoped_courses_batches_students(request.user)
    form = BatchReportForm(request.GET or None, user_college=college)

    selected_course = None
    selected_batch = None
    date_from = ""
    date_to = ""
    report_students = Student.objects.none()
    attendance = Attendance.objects.none()

    if form.is_valid():
        selected_course = form.cleaned_data.get("course")
        selected_batch = form.cleaned_data.get("batch")
        date_from = form.cleaned_data.get("date_from")
        date_to = form.cleaned_data.get("date_to")

        report_students = students
        attendance, _ = scoped_attendance(request.user)
        if selected_course:
            report_students = report_students.filter(course=selected_course)
            attendance = attendance.filter(student__course=selected_course)
        if selected_batch:
            report_students = report_students.filter(batch=selected_batch)
            attendance = attendance.filter(batch=selected_batch)
        if date_from:
            attendance = attendance.filter(date__gte=date_from)
        if date_to:
            attendance = attendance.filter(date__lte=date_to)

    status_counts = attendance.aggregate(
        present=Count("id", filter=Q(status=Attendance.STATUS_PRESENT)),
        absent=Count("id", filter=Q(status=Attendance.STATUS_ABSENT)),
        leave=Count("id", filter=Q(status=Attendance.STATUS_LEAVE)),
    )
    total_present = status_counts["present"] or 0
    total_absent = status_counts["absent"] or 0
    total_leave = status_counts["leave"] or 0
    total_marked = total_present + total_absent + total_leave
    attendance_percentage = round((total_present / total_marked) * 100, 1) if total_marked else 0

    student_rows = []
    for student in report_students.order_by("roll_no"):
        student_records = attendance.filter(student=student)
        present = student_records.filter(status=Attendance.STATUS_PRESENT).count()
        absent = student_records.filter(status=Attendance.STATUS_ABSENT).count()
        leave = student_records.filter(status=Attendance.STATUS_LEAVE).count()
        total = present + absent + leave
        percent = round((present / total) * 100, 1) if total else 0
        student_rows.append(
            {
                "student": student,
                "present": present,
                "absent": absent,
                "leave": leave,
                "percentage": percent,
            }
        )

    return render(
        request,
        "attendance/batch_report.html",
        {
            "form": form,
            "courses": courses,
            "batches": batches,
            "student_rows": student_rows,
            "summary": {
                "total_students": report_students.count(),
                "total_present": total_present,
                "total_absent": total_absent,
                "total_leave": total_leave,
                "attendance_percentage": attendance_percentage,
            },
            "filters": {
                "course": selected_course.pk if selected_course else "",
                "batch": selected_batch.pk if selected_batch else "",
                "date_from": date_from.isoformat() if date_from else "",
                "date_to": date_to.isoformat() if date_to else "",
            },
        },
    )


@login_required
def api_batches(request):
    course_id = request.GET.get("course_id")
    courses, batches, _, _ = scoped_courses_batches_students(request.user)
    if not course_id or not courses.filter(pk=course_id).exists():
        return JsonResponse({"batches": []})
    return JsonResponse(
        {
            "batches": [
                {
                    "id": batch.id,
                    "name": batch.name,
                    "label": f"{batch.name} ({batch.student_count} students)",
                    "status": batch.get_status_display(),
                    "student_count": batch.student_count,
                }
                for batch in batches.filter(course_id=course_id)
            ]
        }
    )


@login_required
def api_students(request):
    batch_id = request.GET.get("batch_id")
    _, batches, students, _ = scoped_courses_batches_students(request.user)
    if not batch_id or not batches.filter(pk=batch_id).exists():
        return JsonResponse({"students": []})
    return JsonResponse(
        {
            "students": [
                {
                    "id": student.id,
                    "roll_no": student.roll_no,
                    "full_name": student.full_name,
                    "father_name": student.father_name or "",
                }
                for student in students.filter(batch_id=batch_id)
            ]
        }
    )
