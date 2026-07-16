from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Length
from django.shortcuts import get_object_or_404, redirect, render

from apps.batches.models import Batch
from apps.attendance.models import Attendance
from apps.core.bulk import can_bulk_delete, deny_bulk_delete, safe_return_url, selected_ids
from apps.courses.models import Course

from .forms import StudentForm
from .models import Student


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def scoped_students(user):
    queryset = Student.objects.select_related("college", "course", "batch")
    college = get_user_college(user)
    if college:
        queryset = queryset.filter(college=college)
    return queryset, college


def order_students(queryset, sort_key="roll_no"):
    if sort_key == "name":
        return queryset.order_by("full_name", "father_name", "roll_no")
    if sort_key == "admission_date":
        return queryset.order_by("admission_date", "roll_no", "full_name")
    return queryset.order_by(Length("roll_no"), "roll_no", "full_name")


@login_required
def student_list(request):
    students, college = scoped_students(request.user)

    search = request.GET.get("q", "").strip()
    course_id = request.GET.get("course", "").strip()
    batch_id = request.GET.get("batch", "").strip()
    gender = request.GET.get("gender", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "roll_no").strip()

    if search:
        students = students.filter(
            Q(roll_no__icontains=search)
            | Q(full_name__icontains=search)
            | Q(father_name__icontains=search)
            | Q(phone__icontains=search)
            | Q(cnic__icontains=search)
        )
    if course_id:
        students = students.filter(course_id=course_id)
    if batch_id:
        students = students.filter(batch_id=batch_id)
    if gender:
        students = students.filter(gender=gender)
    if status:
        students = students.filter(status=status)
    students = order_students(students, sort)

    course_queryset = Course.objects.order_by("name")
    batch_queryset = Batch.objects.select_related("course").order_by("name")
    if college:
        course_queryset = course_queryset.filter(college=college)
        batch_queryset = batch_queryset.filter(college=college)

    paginator = Paginator(students, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "students": page_obj,
        "page_obj": page_obj,
        "courses": course_queryset,
        "batches": batch_queryset,
        "gender_choices": Student.GENDER_CHOICES,
        "status_choices": Student.STATUS_CHOICES,
        "filters": {
            "q": search,
            "course": course_id,
            "batch": batch_id,
            "gender": gender,
            "status": status,
            "sort": sort,
        },
    }
    return render(request, "students/student_list.html", context)


@login_required
def student_add(request):
    college = get_user_college(request.user)
    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES, user_college=college)
        if form.is_valid():
            student = form.save()
            messages.success(request, f"Student {student.full_name} added successfully.")
            return redirect("students:list")
    else:
        form = StudentForm(user_college=college)

    return render(request, "students/student_form.html", {"form": form, "form_title": "Add Student"})


@login_required
def student_detail(request, pk):
    students, _ = scoped_students(request.user)
    student = get_object_or_404(students, pk=pk)
    payments = student.payments.select_related("received_by").order_by("-payment_date", "-created_at")
    attendance_counts = student.attendance_records.aggregate(
        present=Count("id", filter=Q(status=Attendance.STATUS_PRESENT)),
        absent=Count("id", filter=Q(status=Attendance.STATUS_ABSENT)),
        leave=Count("id", filter=Q(status=Attendance.STATUS_LEAVE)),
    )
    present_count = attendance_counts["present"] or 0
    absent_count = attendance_counts["absent"] or 0
    leave_count = attendance_counts["leave"] or 0
    total_attendance = present_count + absent_count + leave_count
    attendance_percentage = round((present_count / total_attendance) * 100, 1) if total_attendance else 0
    latest_attendance = student.attendance_records.order_by("-date", "-created_at")[:10]
    return render(
        request,
        "students/student_detail.html",
        {
            "student": student,
            "payments": payments,
            "attendance_summary": {
                "present": present_count,
                "absent": absent_count,
                "leave": leave_count,
                "percentage": attendance_percentage,
            },
            "latest_attendance": latest_attendance,
        },
    )


@login_required
def student_edit(request, pk):
    students, college = scoped_students(request.user)
    student = get_object_or_404(students, pk=pk)

    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES, instance=student, user_college=college)
        if form.is_valid():
            student = form.save()
            messages.success(request, f"Student {student.full_name} updated successfully.")
            return redirect("students:detail", pk=student.pk)
    else:
        form = StudentForm(instance=student, user_college=college)

    return render(request, "students/student_form.html", {"form": form, "form_title": "Edit Student", "student": student})


@login_required
def student_delete(request, pk):
    students, _ = scoped_students(request.user)
    student = get_object_or_404(students, pk=pk)
    has_linked_records = student.payments.exists() or student.attendance_records.exists()

    if request.method == "POST":
        name = student.full_name
        if has_linked_records:
            if student.status != Student.STATUS_INACTIVE:
                student.status = Student.STATUS_INACTIVE
                student.save(update_fields=["status"])
            messages.warning(request, "Selected student has been marked inactive to protect payment, receipt, and attendance history.")
            return redirect("students:detail", pk=student.pk)
        try:
            student.delete()
            messages.success(request, f"Student {name} deleted successfully.")
            return redirect("students:list")
        except ProtectedError:
            messages.error(request, "This student has linked records and cannot be deleted safely.")
            return redirect("students:detail", pk=student.pk)

    return render(request, "students/student_confirm_delete.html", {"student": student, "has_linked_records": has_linked_records})


@login_required
def student_bulk_delete(request):
    if not can_bulk_delete(request.user):
        return deny_bulk_delete(request, "students:list")
    if request.method != "POST":
        return redirect("students:list")

    students, _ = scoped_students(request.user)
    ids = selected_ids(request)
    return_url = safe_return_url(request, "/students/")
    selected = list(students.filter(pk__in=ids).order_by("roll_no"))
    if not selected:
        messages.warning(request, "Select at least one student.")
        return redirect(return_url)

    def has_history(student):
        return student.payments.exists() or student.attendance_records.exists()

    if request.POST.get("confirm") == "1":
        deleted = 0
        deactivated = 0
        for student in selected:
            if has_history(student):
                if student.status != Student.STATUS_INACTIVE:
                    student.status = Student.STATUS_INACTIVE
                    student.save(update_fields=["status"])
                deactivated += 1
            else:
                student.delete()
                deleted += 1
        messages.success(request, "Selected students were processed successfully. Students with related records were marked inactive to protect history.")
        return redirect(return_url)

    items = [
        {
            "label": f"{student.roll_no} - {student.full_name}",
            "detail": f"{student.course.name} | {student.batch.name}",
            "warning": "Will be marked inactive" if has_history(student) else "",
        }
        for student in selected
    ]
    return render(
        request,
        "partials/bulk_confirm_delete.html",
        {
            "module_name": "Students",
            "active_section": "students",
            "items": items,
            "protected_items": [item for item in items if item["warning"]],
            "ids": ",".join(str(student.pk) for student in selected),
            "return_url": return_url,
            "warning_text": "Students with payment, receipt, or attendance history will be marked inactive instead of permanently deleted.",
        },
    )
