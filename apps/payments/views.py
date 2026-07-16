from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.batches.models import Batch
from apps.core.bulk import can_bulk_delete, deny_bulk_delete, safe_return_url, selected_ids
from apps.courses.models import Course
from apps.receipts.models import Receipt
from apps.students.models import Student

from .forms import PaymentForm
from .models import Payment


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


def scoped_payments(user):
    queryset = Payment.objects.select_related("college", "student", "student__course", "student__batch", "received_by")
    college = get_user_college(user)
    if college:
        queryset = queryset.filter(college=college)
    return queryset, college


def ensure_receipt(payment):
    receipt, _ = Receipt.objects.get_or_create(
        college=payment.college,
        payment=payment,
        defaults={"receipt_number": payment.receipt_no},
    )
    if receipt.receipt_number != payment.receipt_no:
        receipt.receipt_number = payment.receipt_no
        receipt.save(update_fields=["receipt_number"])
    return receipt


def scoped_courses_and_batches(user):
    college = get_user_college(user)
    courses = Course.objects.order_by("name")
    batches = Batch.objects.select_related("course").order_by("-start_date", "name")
    students = Student.objects.select_related("course", "batch").order_by("roll_no")
    if college:
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)
        students = students.filter(college=college)
    return courses, batches, students, college


@login_required
def payment_list(request):
    payments, college = scoped_payments(request.user)
    search = request.GET.get("q", "").strip()
    course_id = request.GET.get("course", "").strip()
    batch_id = request.GET.get("batch", "").strip()
    method = request.GET.get("payment_method", "").strip()
    payment_date = request.GET.get("payment_date", "").strip()
    if search:
        payments = payments.filter(
            Q(receipt_no__icontains=search)
            | Q(student__full_name__icontains=search)
            | Q(student__father_name__icontains=search)
            | Q(student__roll_no__icontains=search)
            | Q(student__phone__icontains=search)
            | Q(student__cnic__icontains=search)
        )
    if course_id:
        payments = payments.filter(student__course_id=course_id)
    if batch_id:
        payments = payments.filter(student__batch_id=batch_id)
    if method:
        payments = payments.filter(payment_method=method)
    if payment_date:
        payments = payments.filter(payment_date=payment_date)
    courses = Course.objects.order_by("name")
    batches = Batch.objects.select_related("course").order_by("name")
    if college:
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)
    page_obj = Paginator(payments.order_by("-payment_date", "-created_at"), 10).get_page(request.GET.get("page"))
    return render(
        request,
        "payments/payment_list.html",
        {
            "payments": page_obj,
            "page_obj": page_obj,
            "courses": courses,
            "batches": batches,
            "method_choices": Payment.PAYMENT_METHOD_CHOICES,
            "filters": {
                "q": search,
                "course": course_id,
                "batch": batch_id,
                "payment_method": method,
                "payment_date": payment_date,
            },
        },
    )


@login_required
def payment_add(request):
    college = get_user_college(request.user)
    initial_student = request.GET.get("student")
    initial_student_obj = None
    if initial_student:
        students = Student.objects.all()
        if college:
            students = students.filter(college=college)
        initial_student_obj = students.filter(pk=initial_student).first()
    if request.method == "POST":
        form = PaymentForm(request.POST, user_college=college, user=request.user)
        if form.is_valid():
            payment = form.save()
            receipt = ensure_receipt(payment)
            messages.success(request, f"Payment recorded successfully. Receipt {payment.receipt_no} generated.")
            return redirect("receipts:detail", pk=receipt.pk)
    else:
        form = PaymentForm(user_college=college, user=request.user, initial_student=initial_student_obj)
    return render(request, "payments/payment_form.html", {"form": form, "form_title": "Record Payment"})


@login_required
def payment_detail(request, pk):
    payments, _ = scoped_payments(request.user)
    payment = get_object_or_404(payments, pk=pk)
    receipt = ensure_receipt(payment)
    return render(request, "payments/payment_detail.html", {"payment": payment, "receipt": receipt})


@login_required
def payment_edit(request, pk):
    payments, college = scoped_payments(request.user)
    payment = get_object_or_404(payments, pk=pk)
    if request.method == "POST":
        form = PaymentForm(request.POST, instance=payment, user_college=college, user=request.user)
        if form.is_valid():
            payment = form.save()
            ensure_receipt(payment)
            messages.success(request, f"Payment {payment.receipt_no} updated successfully.")
            return redirect("payments:detail", pk=payment.pk)
    else:
        form = PaymentForm(instance=payment, user_college=college, user=request.user)
    return render(request, "payments/payment_form.html", {"form": form, "form_title": "Edit Payment", "payment": payment})


@login_required
def payment_delete(request, pk):
    payments, _ = scoped_payments(request.user)
    payment = get_object_or_404(payments, pk=pk)
    if request.method == "POST":
        receipt_no = payment.receipt_no
        Receipt.objects.filter(payment=payment).delete()
        payment.delete()
        messages.success(request, f"Payment {receipt_no} deleted successfully.")
        return redirect("payments:list")
    return render(request, "payments/payment_confirm_delete.html", {"payment": payment})


@login_required
def payment_bulk_delete(request):
    if not can_bulk_delete(request.user, financial=True):
        return deny_bulk_delete(request, "payments:list", financial=True)
    if request.method != "POST":
        return redirect("payments:list")

    payments, _ = scoped_payments(request.user)
    ids = selected_ids(request)
    return_url = safe_return_url(request, "/payments/")
    selected = list(payments.filter(pk__in=ids).order_by("-payment_date", "-created_at"))
    if not selected:
        messages.warning(request, "Select at least one payment.")
        return redirect(return_url)

    if request.POST.get("confirm") == "1":
        deleted = 0
        for payment in selected:
            Receipt.objects.filter(payment=payment).delete()
            payment.delete()
            deleted += 1
        messages.success(request, f"{deleted} payments and matching receipts deleted successfully.")
        return redirect(return_url)

    items = [
        {
            "label": f"{payment.receipt_no} - {payment.student.full_name}",
            "detail": f"{payment.payment_date} | Rs {payment.paid_amount}",
            "warning": "Financial record",
        }
        for payment in selected
    ]
    return render(
        request,
        "partials/bulk_confirm_delete.html",
        {
            "module_name": "Payments",
            "active_section": "payments",
            "items": items,
            "protected_items": items,
            "ids": ",".join(str(payment.pk) for payment in selected),
            "return_url": return_url,
            "warning_text": "Payments are financial records. Matching receipts will also be deleted. This action is restricted to superusers.",
        },
    )


@login_required
def api_batches(request):
    course_id = request.GET.get("course_id")
    courses, batches, _, _ = scoped_courses_and_batches(request.user)
    if not course_id or not courses.filter(pk=course_id).exists():
        return JsonResponse({"batches": []})
    batches = batches.filter(course_id=course_id)
    return JsonResponse(
        {
            "batches": [
                {"id": batch.id, "name": batch.name, "status": batch.get_status_display()}
                for batch in batches
            ]
        }
    )


@login_required
def api_students(request):
    batch_id = request.GET.get("batch_id")
    _, batches, students, _ = scoped_courses_and_batches(request.user)
    if not batch_id or not batches.filter(pk=batch_id).exists():
        return JsonResponse({"students": []})
    student_rows = []
    for student in students.filter(batch_id=batch_id):
        remaining = student.remaining_balance()
        if remaining <= 0:
            continue
        student_rows.append(
            {
                "id": student.id,
                "label": f"{student.roll_no} - {student.full_name} - {student.father_name or 'Father name not set'} - Balance Rs {remaining}",
                "remaining_balance": str(remaining),
            }
        )
    return JsonResponse({"students": student_rows})
