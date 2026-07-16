from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from apps.batches.models import Batch
from apps.core.bulk import can_bulk_delete, deny_bulk_delete, safe_return_url, selected_ids
from apps.students.models import Student

from .forms import CourseForm
from .models import Course


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def scoped_courses(user):
    queryset = Course.objects.select_related("college").annotate(
        total_batches=Count("batches", distinct=True),
        total_students=Count("students", distinct=True),
    )
    college = get_user_college(user)
    if college:
        queryset = queryset.filter(college=college)
    return queryset, college


@login_required
def course_list(request):
    courses, _ = scoped_courses(request.user)
    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        courses = courses.filter(Q(name__icontains=search) | Q(duration__icontains=search))
    if status:
        courses = courses.filter(status=status)

    paginator = Paginator(courses.order_by("name"), 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "courses/course_list.html",
        {
            "courses": page_obj,
            "page_obj": page_obj,
            "status_choices": Course.STATUS_CHOICES,
            "filters": {"q": search, "status": status},
        },
    )


@login_required
def course_add(request):
    college = get_user_college(request.user)
    if request.method == "POST":
        form = CourseForm(request.POST, user_college=college)
        if form.is_valid():
            course = form.save()
            messages.success(request, f"Course {course.name} added successfully.")
            return redirect("courses:list")
    else:
        form = CourseForm(user_college=college)

    return render(request, "courses/course_form.html", {"form": form, "form_title": "Add Course"})


@login_required
def course_detail(request, pk):
    courses, college = scoped_courses(request.user)
    course = get_object_or_404(courses, pk=pk)
    batches = Batch.objects.filter(course=course).order_by("-start_date", "name")
    students = Student.objects.filter(course=course).select_related("batch").order_by("roll_no")
    if college:
        batches = batches.filter(college=college)
        students = students.filter(college=college)
    return render(
        request,
        "courses/course_detail.html",
        {"course": course, "batches": batches, "students": students},
    )


@login_required
def course_edit(request, pk):
    courses, college = scoped_courses(request.user)
    course = get_object_or_404(courses, pk=pk)
    if request.method == "POST":
        form = CourseForm(request.POST, instance=course, user_college=college)
        if form.is_valid():
            course = form.save()
            messages.success(request, f"Course {course.name} updated successfully.")
            return redirect("courses:list")
    else:
        form = CourseForm(instance=course, user_college=college)

    return render(request, "courses/course_form.html", {"form": form, "form_title": "Edit Course", "course": course})


@login_required
def course_delete(request, pk):
    courses, _ = scoped_courses(request.user)
    course = get_object_or_404(courses, pk=pk)
    has_linked_records = course.batches.exists() or course.students.exists()

    if request.method == "POST":
        name = course.name
        try:
            course.delete()
            messages.success(request, f"Course {name} deleted successfully.")
            return redirect("courses:list")
        except ProtectedError:
            messages.error(request, "This course has linked batches or students and cannot be deleted safely.")
            return redirect("courses:detail", pk=course.pk)

    return render(
        request,
        "courses/course_confirm_delete.html",
        {"course": course, "has_linked_records": has_linked_records},
    )


@login_required
def course_bulk_delete(request):
    if not can_bulk_delete(request.user):
        return deny_bulk_delete(request, "courses:list")
    if request.method != "POST":
        return redirect("courses:list")

    courses, _ = scoped_courses(request.user)
    ids = selected_ids(request)
    return_url = safe_return_url(request, "/courses/")
    selected = list(courses.filter(pk__in=ids).order_by("name"))
    if not selected:
        messages.warning(request, "Select at least one course.")
        return redirect(return_url)

    def is_protected(course):
        return course.batches.exists() or course.students.exists()

    if request.POST.get("confirm") == "1":
        deleted = 0
        skipped = 0
        for course in selected:
            if is_protected(course):
                skipped += 1
                continue
            course.delete()
            deleted += 1
        if deleted:
            messages.success(request, f"{deleted} courses deleted successfully.")
        if skipped:
            messages.warning(request, f"{skipped} courses had related batches/students and could not be deleted.")
        return redirect(return_url)

    items = [
        {
            "label": course.name,
            "detail": course.duration or "",
            "warning": "Protected" if is_protected(course) else "",
        }
        for course in selected
    ]
    return render(
        request,
        "partials/bulk_confirm_delete.html",
        {
            "module_name": "Courses",
            "active_section": "courses",
            "items": items,
            "protected_items": [item for item in items if item["warning"]],
            "ids": ",".join(str(course.pk) for course in selected),
            "return_url": return_url,
            "warning_text": "Courses with related batches or students cannot be deleted.",
        },
    )
