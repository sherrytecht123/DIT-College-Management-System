from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.batches.models import Batch
from apps.courses.models import Course
from apps.students.models import Student

from .models import Payment


class StudentChoiceField(forms.ModelChoiceField):
    def __init__(self, *args, payment_instance=None, **kwargs):
        self.payment_instance = payment_instance
        super().__init__(*args, **kwargs)

    def label_from_instance(self, obj):
        remaining = obj.remaining_balance()
        if self.payment_instance and self.payment_instance.pk and self.payment_instance.student_id == obj.id:
            remaining += self.payment_instance.paid_amount
        father_name = obj.father_name or "Father name not set"
        return f"{obj.roll_no} - {obj.full_name} - {father_name} - Balance Rs {remaining}"


class PaymentForm(forms.ModelForm):
    course = forms.ModelChoiceField(queryset=Course.objects.none(), required=True)
    batch = forms.ModelChoiceField(queryset=Batch.objects.none(), required=True)
    student = StudentChoiceField(queryset=Student.objects.none(), required=True)

    class Meta:
        model = Payment
        fields = ["student", "paid_amount", "payment_method", "payment_date", "remarks"]
        widgets = {
            "payment_date": forms.DateInput(attrs={"type": "date"}),
            "remarks": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "paid_amount": "Paid Amount",
            "payment_method": "Payment Method",
            "payment_date": "Payment Date",
        }

    def __init__(self, *args, user_college=None, user=None, initial_student=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_college = user_college
        self.user = user
        self.order_fields(["course", "batch", "student", "paid_amount", "payment_method", "payment_date", "remarks"])
        self.fields["student"].payment_instance = self.instance
        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()

        courses = Course.objects.order_by("name")
        batches = Batch.objects.select_related("course").order_by("-start_date", "name")
        students = Student.objects.select_related("course", "batch", "college").order_by("roll_no")
        if user_college:
            courses = courses.filter(college=user_college)
            batches = batches.filter(college=user_college)
            students = students.filter(college=user_college)
        self.fields["course"].queryset = courses

        selected_course_id = self.data.get("course") if self.is_bound else None
        selected_batch_id = self.data.get("batch") if self.is_bound else None
        selected_student = initial_student

        if self.instance.pk and self.instance.student_id:
            selected_student = self.instance.student
        if selected_student:
            self.fields["course"].initial = selected_student.course
            self.fields["batch"].initial = selected_student.batch
            self.fields["student"].initial = selected_student
            selected_course_id = selected_course_id or selected_student.course_id
            selected_batch_id = selected_batch_id or selected_student.batch_id

        if selected_course_id:
            batches = batches.filter(course_id=selected_course_id)
        else:
            batches = batches.none()
        self.fields["batch"].queryset = batches

        if selected_batch_id:
            students = students.filter(batch_id=selected_batch_id)
            students = [student for student in students if self.student_can_pay(student)]
            if selected_student and selected_student not in students:
                students.append(selected_student)
            self.fields["student"].queryset = Student.objects.filter(pk__in=[student.pk for student in students]).select_related("course", "batch", "college").order_by("roll_no")
        else:
            self.fields["student"].queryset = Student.objects.none()

        if not self.is_bound and not self.instance.pk:
            self.fields["payment_date"].initial = timezone.localdate()

    def student_can_pay(self, student):
        remaining = student.remaining_balance()
        if self.instance.pk and self.instance.student_id == student.id:
            remaining += self.instance.paid_amount
        return remaining > Decimal("0.00")

    def clean_paid_amount(self):
        paid_amount = self.cleaned_data.get("paid_amount")
        if paid_amount is None or paid_amount <= Decimal("0.00"):
            raise ValidationError("Paid amount must be greater than zero.")
        return paid_amount

    def clean(self):
        cleaned_data = super().clean()
        course = cleaned_data.get("course")
        batch = cleaned_data.get("batch")
        student = cleaned_data.get("student")
        paid_amount = cleaned_data.get("paid_amount")
        if not student or paid_amount is None:
            return cleaned_data

        if course and batch and batch.course_id != course.id:
            self.add_error("batch", "Batch must belong to the selected course.")
        if batch and student and student.batch_id != batch.id:
            self.add_error("student", "Student must belong to the selected batch.")
        if course and student and student.course_id != course.id:
            self.add_error("student", "Student must belong to the selected course.")

        remaining = student.remaining_balance()
        if self.instance.pk and self.instance.student_id == student.id:
            remaining += self.instance.paid_amount

        if remaining <= Decimal("0.00"):
            self.add_error("student", "This student has no remaining balance.")
        elif paid_amount > remaining:
            self.add_error("paid_amount", f"Paid amount cannot exceed remaining balance of Rs {remaining}.")
        return cleaned_data

    def save(self, commit=True):
        payment = super().save(commit=False)
        payment.college = payment.student.college
        if self.user and not payment.received_by_id:
            payment.received_by = self.user
        if commit:
            payment.save()
        return payment
