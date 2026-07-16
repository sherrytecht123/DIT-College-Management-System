from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.bulk import can_bulk_delete, deny_bulk_delete, safe_return_url, selected_ids
from apps.courses.models import Course
from apps.students.models import Student

from .forms import BatchForm
from .models import Batch


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def scoped_batches(user):
    queryset = Batch.objects.select_related("college", "course").annotate(total_students=Count("students", distinct=True))
    college = get_user_college(user)
    if college:
        queryset = queryset.filter(college=college)
    return queryset, college


@login_required
def batch_list(request):
    batches, college = scoped_batches(request.user)
    search = request.GET.get("q", "").strip()
    course_id = request.GET.get("course", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        batches = batches.filter(Q(name__icontains=search) | Q(course__name__icontains=search))
    if course_id:
        batches = batches.filter(course_id=course_id)
    if status:
        batches = batches.filter(status=status)

    courses = Course.objects.order_by("name")
    if college:
        courses = courses.filter(college=college)

    paginator = Paginator(batches.order_by("-start_date", "name"), 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "batches/batch_list.html",
        {
            "batches": page_obj,
            "page_obj": page_obj,
            "courses": courses,
            "status_choices": Batch.STATUS_CHOICES,
            "filters": {"q": search, "course": course_id, "status": status},
        },
    )


@login_required
def batch_add(request):
    college = get_user_college(request.user)
    if request.method == "POST":
        form = BatchForm(request.POST, user_college=college)
        if form.is_valid():
            batch = form.save()
            messages.success(request, f"Batch {batch.name} added successfully.")
            return redirect("batches:list")
    else:
        form = BatchForm(user_college=college)

    return render(request, "batches/batch_form.html", {"form": form, "form_title": "Add Batch"})


@login_required
def batch_detail(request, pk):
    batches, college = scoped_batches(request.user)
    batch = get_object_or_404(batches, pk=pk)
    students = Student.objects.filter(batch=batch).select_related("course").order_by("roll_no")
    if college:
        students = students.filter(college=college)
    return render(request, "batches/batch_detail.html", {"batch": batch, "students": students})


@login_required
def batch_edit(request, pk):
    batches, college = scoped_batches(request.user)
    batch = get_object_or_404(batches, pk=pk)
    if request.method == "POST":
        form = BatchForm(request.POST, instance=batch, user_college=college)
        if form.is_valid():
            batch = form.save()
            messages.success(request, f"Batch {batch.name} updated successfully.")
            return redirect("batches:list")
    else:
        form = BatchForm(instance=batch, user_college=college)

    return render(request, "batches/batch_form.html", {"form": form, "form_title": "Edit Batch", "batch": batch})


@login_required
def batch_delete(request, pk):
    batches, _ = scoped_batches(request.user)
    batch = get_object_or_404(batches, pk=pk)
    has_linked_records = batch.students.exists()

    if request.method == "POST":
        name = batch.name
        try:
            batch.delete()
            messages.success(request, f"Batch {name} deleted successfully.")
            return redirect("batches:list")
        except ProtectedError:
            messages.error(request, "This batch has linked students and cannot be deleted safely.")
            return redirect("batches:detail", pk=batch.pk)

    return render(
        request,
        "batches/batch_confirm_delete.html",
        {"batch": batch, "has_linked_records": has_linked_records},
    )


@login_required
def batch_bulk_delete(request):
    if not can_bulk_delete(request.user):
        return deny_bulk_delete(request, "batches:list")
    if request.method != "POST":
        return redirect("batches:list")

    batches, _ = scoped_batches(request.user)
    ids = selected_ids(request)
    return_url = safe_return_url(request, "/batches/")
    selected = list(batches.filter(pk__in=ids).order_by("name"))
    if not selected:
        messages.warning(request, "Select at least one batch.")
        return redirect(return_url)

    def is_protected(batch):
        return batch.students.exists() or batch.attendance_records.exists()

    if request.POST.get("confirm") == "1":
        deleted = 0
        skipped = 0
        for batch in selected:
            if is_protected(batch):
                skipped += 1
                continue
            batch.delete()
            deleted += 1
        if deleted:
            messages.success(request, f"{deleted} batches deleted successfully.")
        if skipped:
            messages.warning(request, f"{skipped} batches had related students/attendance and could not be deleted.")
        return redirect(return_url)

    items = [
        {
            "label": batch.name,
            "detail": batch.course.name,
            "warning": "Protected" if is_protected(batch) else "",
        }
        for batch in selected
    ]
    return render(
        request,
        "partials/bulk_confirm_delete.html",
        {
            "module_name": "Batches",
            "active_section": "batches",
            "items": items,
            "protected_items": [item for item in items if item["warning"]],
            "ids": ",".join(str(batch.pk) for batch in selected),
            "return_url": return_url,
            "warning_text": "Batches with related students or attendance records cannot be deleted.",
        },
    )
