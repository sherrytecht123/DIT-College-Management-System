from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q, Sum
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.batches.models import Batch
from apps.courses.models import Course
from apps.fees.models import FeeStructure
from apps.payments.models import Payment
from apps.receipts.models import Receipt
from apps.students.models import Student


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return redirect("login")


def get_user_college(user):
    if user.is_superuser:
        return None
    try:
        return user.profile.college
    except ObjectDoesNotExist:
        return None


@login_required
def dashboard(request):
    college = get_user_college(request.user)

    students = Student.objects.select_related("college", "course", "batch")
    courses = Course.objects.select_related("college")
    batches = Batch.objects.select_related("college", "course")
    payments = Payment.objects.select_related("college", "student")
    fee_structures = FeeStructure.objects.select_related("college", "course")

    if college:
        students = students.filter(college=college)
        courses = courses.filter(college=college)
        batches = batches.filter(college=college)
        payments = payments.filter(college=college)
        fee_structures = fee_structures.filter(college=college)

    today = timezone.localdate()
    month_start = today.replace(day=1)
    if month_start.month == 12:
        next_month_start = month_start.replace(year=month_start.year + 1, month=1)
    else:
        next_month_start = month_start.replace(month=month_start.month + 1)

    this_month_payments = payments.filter(
        payment_date__gte=month_start,
        payment_date__lt=next_month_start,
    )
    total_received_fee = payments.aggregate(total=Sum("paid_amount"))["total"] or 0
    total_student_fee = students.aggregate(total=Sum("total_fee"))["total"] or 0

    context = {
        "college": college,
        "total_students": students.count(),
        "male_students": students.filter(gender=Student.GENDER_MALE).count(),
        "female_students": students.filter(gender=Student.GENDER_FEMALE).count(),
        "total_batches": batches.count(),
        "active_courses": courses.filter(status=Course.STATUS_ACTIVE).count(),
        "this_month_collection": this_month_payments.aggregate(total=Sum("paid_amount"))["total"] or 0,
        "total_received_fee": total_received_fee,
        "remaining_balance": total_student_fee - total_received_fee,
        "courses": courses.order_by("name")[:8],
        "recent_batches": batches.order_by("-start_date", "-created_at")[:6],
        "recent_students": students.order_by("-created_at")[:8],
        "latest_payments": this_month_payments.order_by("-payment_date", "-created_at")[:8],
        "fee_structures": fee_structures.order_by("course__name")[:6],
    }
    return render(request, "dashboard/index.html", context)


@login_required
def global_search(request):
    query = request.GET.get("q", "").strip()
    college = get_user_college(request.user)

    students = Student.objects.select_related("college", "course", "batch").none()
    payments = Payment.objects.select_related("college", "student", "student__course", "student__batch").none()
    receipts = Receipt.objects.select_related("college", "payment", "payment__student").none()
    courses = Course.objects.select_related("college").none()
    batches = Batch.objects.select_related("college", "course").none()

    if query:
        students = Student.objects.select_related("college", "course", "batch").filter(
            Q(roll_no__icontains=query)
            | Q(full_name__icontains=query)
            | Q(father_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(cnic__icontains=query)
        )
        payments = Payment.objects.select_related("college", "student", "student__course", "student__batch").filter(
            Q(receipt_no__icontains=query)
            | Q(student__full_name__icontains=query)
            | Q(student__roll_no__icontains=query)
            | Q(payment_method__icontains=query)
        )
        receipts = Receipt.objects.select_related("college", "payment", "payment__student").filter(
            Q(receipt_number__icontains=query)
            | Q(payment__receipt_no__icontains=query)
            | Q(payment__student__full_name__icontains=query)
            | Q(payment__student__roll_no__icontains=query)
        )
        courses = Course.objects.select_related("college").filter(
            Q(name__icontains=query) | Q(duration__icontains=query) | Q(status__icontains=query)
        )
        batches = Batch.objects.select_related("college", "course").filter(
            Q(name__icontains=query)
            | Q(course__name__icontains=query)
            | Q(status__icontains=query)
            | Q(timing__icontains=query)
        )

        if college:
            students = students.filter(college=college)
            payments = payments.filter(college=college)
            receipts = receipts.filter(college=college)
            courses = courses.filter(college=college)
            batches = batches.filter(college=college)

    context = {
        "query": query,
        "students": students.order_by("roll_no")[:10],
        "payments": payments.order_by("-payment_date", "-created_at")[:10],
        "receipts": receipts.order_by("-generated_at")[:10],
        "courses": courses.order_by("name")[:10],
        "batches": batches.order_by("-start_date", "name")[:10],
    }
    context["total_results"] = sum(len(context[key]) for key in ["students", "payments", "receipts", "courses", "batches"])
    return render(request, "search/search_results.html", context)
