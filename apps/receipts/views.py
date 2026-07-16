from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.bulk import can_bulk_delete, deny_bulk_delete, safe_return_url, selected_ids

from .models import Receipt


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def scoped_receipts(user):
    queryset = Receipt.objects.select_related(
        "college",
        "payment",
        "payment__student",
        "payment__student__course",
        "payment__student__batch",
        "payment__received_by",
    )
    college = get_user_college(user)
    if college:
        queryset = queryset.filter(college=college)
    return queryset, college


def receipt_context(receipt, print_mode=False):
    payment = receipt.payment
    student = payment.student
    total_paid = student.total_paid()
    previous_paid = total_paid - payment.paid_amount
    if previous_paid < Decimal("0.00"):
        previous_paid = Decimal("0.00")
    return {
        "receipt": receipt,
        "payment": payment,
        "student": student,
        "previous_paid": previous_paid,
        "total_paid": total_paid,
        "remaining_balance": student.remaining_balance(),
        "print_mode": print_mode,
    }


@login_required
def receipt_list(request):
    receipts, _ = scoped_receipts(request.user)
    search = request.GET.get("q", "").strip()
    if search:
        receipts = receipts.filter(
            Q(receipt_number__icontains=search)
            | Q(payment__receipt_no__icontains=search)
            | Q(payment__student__full_name__icontains=search)
            | Q(payment__student__father_name__icontains=search)
            | Q(payment__student__roll_no__icontains=search)
            | Q(payment__student__phone__icontains=search)
            | Q(payment__student__cnic__icontains=search)
        )
    page_obj = Paginator(receipts.order_by("-generated_at"), 10).get_page(request.GET.get("page"))
    return render(request, "receipts/receipt_list.html", {"receipts": page_obj, "page_obj": page_obj, "filters": {"q": search}})


@login_required
def receipt_detail(request, pk):
    receipts, _ = scoped_receipts(request.user)
    receipt = get_object_or_404(receipts, pk=pk)
    return render(request, "receipts/receipt_detail.html", receipt_context(receipt))


@login_required
def receipt_print(request, pk):
    receipts, _ = scoped_receipts(request.user)
    receipt = get_object_or_404(receipts, pk=pk)
    return render(request, "receipts/receipt_print.html", receipt_context(receipt, print_mode=True))


@login_required
def receipt_bulk_delete(request):
    if not can_bulk_delete(request.user, financial=True):
        return deny_bulk_delete(request, "receipts:list", financial=True)
    if request.method != "POST":
        return redirect("receipts:list")

    receipts, _ = scoped_receipts(request.user)
    ids = selected_ids(request)
    return_url = safe_return_url(request, "/receipts/")
    selected = list(receipts.filter(pk__in=ids).order_by("-generated_at"))
    if not selected:
        messages.warning(request, "Select at least one receipt.")
        return redirect(return_url)

    if request.POST.get("confirm") == "1":
        skipped = len(selected)
        messages.warning(request, f"{skipped} receipts are linked to payments and were not deleted. Delete the matching payment only if removal is truly required.")
        return redirect(return_url)

    items = [
        {
            "label": receipt.receipt_number,
            "detail": f"{receipt.payment.student.full_name} | Rs {receipt.payment.paid_amount}",
            "warning": "Linked payment",
        }
        for receipt in selected
    ]
    return render(
        request,
        "partials/bulk_confirm_delete.html",
        {
            "module_name": "Receipts",
            "active_section": "receipts",
            "items": items,
            "protected_items": items,
            "ids": ",".join(str(receipt.pk) for receipt in selected),
            "return_url": return_url,
            "warning_text": "Receipts are financial records linked to payments. They will not be deleted directly.",
        },
    )
