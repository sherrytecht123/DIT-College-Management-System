from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.batches.models import Batch
from apps.core.bulk import can_bulk_delete, deny_bulk_delete, safe_return_url, selected_ids
from apps.courses.models import Course

from .forms import FeeStructureForm
from .models import FeeStructure


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def scoped_fees(user):
    queryset = FeeStructure.objects.select_related("college", "course", "batch")
    college = get_user_college(user)
    if college:
        queryset = queryset.filter(college=college)
    return queryset, college


def fee_total(fee):
    return sum(
        [
            fee.admission_fee,
            fee.tuition_fee,
            fee.examination_fee,
            fee.registration_fee,
            fee.other_fee,
        ],
        Decimal("0.00"),
    )


@login_required
def fee_list(request):
    fees, college = scoped_fees(request.user)
    search = request.GET.get("q", "").strip()
    course_id = request.GET.get("course", "").strip()
    batch_id = request.GET.get("batch", "").strip()
    if search:
        fees = fees.filter(Q(course__name__icontains=search) | Q(batch__name__icontains=search))
    if course_id:
        fees = fees.filter(course_id=course_id)
    if batch_id:
        fees = fees.filter(batch_id=batch_id)
    courses = Course.objects.order_by("name")
    batches = Batch.objects.select_related("course").order_by("-start_date", "name")
    if college:
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)
    return render(
        request,
        "fees/fee_list.html",
        {
            "fees": fees.order_by("course__name", "batch__name"),
            "courses": courses,
            "batches": batches,
            "filters": {"q": search, "course": course_id, "batch": batch_id},
        },
    )


@login_required
def fee_add(request):
    college = get_user_college(request.user)
    if request.method == "POST":
        form = FeeStructureForm(request.POST, user_college=college)
        if form.is_valid():
            fee = form.save()
            messages.success(request, f"Fee structure for {fee.course.name} added successfully.")
            return redirect("fees:list")
    else:
        form = FeeStructureForm(user_college=college)
    return render(request, "fees/fee_form.html", {"form": form, "form_title": "Add Fee Structure"})


@login_required
def fee_detail(request, pk):
    fees, _ = scoped_fees(request.user)
    fee = get_object_or_404(fees, pk=pk)
    return render(request, "fees/fee_detail.html", {"fee": fee, "total_fee": fee_total(fee)})


@login_required
def fee_edit(request, pk):
    fees, college = scoped_fees(request.user)
    fee = get_object_or_404(fees, pk=pk)
    if request.method == "POST":
        form = FeeStructureForm(request.POST, instance=fee, user_college=college)
        if form.is_valid():
            fee = form.save()
            messages.success(request, f"Fee structure for {fee.course.name} updated successfully.")
            return redirect("fees:list")
    else:
        form = FeeStructureForm(instance=fee, user_college=college)
    return render(request, "fees/fee_form.html", {"form": form, "form_title": "Edit Fee Structure", "fee": fee})


@login_required
def fee_delete(request, pk):
    fees, _ = scoped_fees(request.user)
    fee = get_object_or_404(fees, pk=pk)
    if request.method == "POST":
        course_name = fee.course.name
        fee.delete()
        messages.success(request, f"Fee structure for {course_name} deleted successfully.")
        return redirect("fees:list")
    return render(request, "fees/fee_confirm_delete.html", {"fee": fee})


@login_required
def fee_bulk_delete(request):
    if not can_bulk_delete(request.user):
        return deny_bulk_delete(request, "fees:list")
    if request.method != "POST":
        return redirect("fees:list")

    fees, _ = scoped_fees(request.user)
    ids = selected_ids(request)
    return_url = safe_return_url(request, "/fees/")
    selected = list(fees.filter(pk__in=ids).order_by("course__name", "batch__name"))
    if not selected:
        messages.warning(request, "Select at least one fee structure.")
        return redirect(return_url)

    if request.POST.get("confirm") == "1":
        deleted = len(selected)
        for fee in selected:
            fee.delete()
        messages.success(request, f"{deleted} fee structures deleted successfully.")
        return redirect(return_url)

    items = [
        {
            "label": f"{fee.course.name} - {fee.batch.name if fee.batch_id else 'No batch'}",
            "detail": f"Total Rs {fee_total(fee)}",
            "warning": "",
        }
        for fee in selected
    ]
    return render(
        request,
        "partials/bulk_confirm_delete.html",
        {
            "module_name": "Fee Structures",
            "active_section": "fees",
            "items": items,
            "protected_items": [],
            "ids": ",".join(str(fee.pk) for fee in selected),
            "return_url": return_url,
            "warning_text": "Selected fee structures will be deleted after confirmation.",
        },
    )


@login_required
def api_batches(request):
    course_id = request.GET.get("course_id")
    college = get_user_college(request.user)
    courses = Course.objects.all()
    batches = Batch.objects.select_related("course").order_by("-start_date", "name")
    if college:
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)
    if not course_id or not courses.filter(pk=course_id).exists():
        return JsonResponse({"batches": []})
    return JsonResponse(
        {
            "batches": [
                {"id": batch.id, "name": batch.name, "status": batch.get_status_display()}
                for batch in batches.filter(course_id=course_id)
            ]
        }
    )
