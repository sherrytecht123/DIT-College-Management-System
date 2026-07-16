from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from apps.batches.models import Batch
from apps.colleges.models import College
from apps.courses.models import Course

from .models import Student


class StudentForm(forms.ModelForm):
    new_batch_number = forms.IntegerField(
        label="New Batch Number",
        required=False,
        min_value=1,
        widget=forms.NumberInput(attrs={"placeholder": "Example: 14"}),
        help_text="If the batch is not in the list, enter its number here. Example: 14 creates Course Name - Batch 14.",
    )

    class Meta:
        model = Student
        fields = [
            "college",
            "roll_no",
            "full_name",
            "father_name",
            "gender",
            "phone",
            "cnic",
            "address",
            "course",
            "batch",
            "new_batch_number",
            "admission_date",
            "total_fee",
            "status",
            "photo",
        ]
        widgets = {
            "admission_date": forms.DateInput(attrs={"type": "date"}),
            "address": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "roll_no": "Roll No",
            "full_name": "Full Name",
            "father_name": "Father Name",
            "cnic": "CNIC",
            "admission_date": "Admission Date",
            "total_fee": "Total Fee",
        }

    def __init__(self, *args, user_college=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_college = user_college

        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{existing} {base_class}".strip()

        selected_course_id = self.data.get("course") if self.is_bound else None
        if self.instance.pk and self.instance.course_id:
            selected_course_id = selected_course_id or self.instance.course_id

        if user_college:
            self.fields.pop("college")
            self.fields["course"].queryset = Course.objects.filter(college=user_college).order_by("name")
            batches = Batch.objects.filter(college=user_college).order_by("-start_date", "name")
        else:
            self.fields["college"].queryset = College.objects.order_by("name")
            self.fields["course"].queryset = Course.objects.select_related("college").order_by("college__name", "name")
            batches = Batch.objects.select_related("college", "course").order_by("college__name", "name")

        if selected_course_id:
            batches = batches.filter(course_id=selected_course_id)
        elif not self.instance.pk:
            batches = batches.none()
        self.fields["batch"].queryset = batches
        self.fields["batch"].required = False
        self.fields["batch"].help_text = "Choose an existing batch, or enter New Batch Number to create one."

    def clean_total_fee(self):
        total_fee = self.cleaned_data.get("total_fee")
        if total_fee is not None and total_fee < Decimal("0.00"):
            raise ValidationError("Total fee cannot be negative.")
        return total_fee

    def clean(self):
        cleaned_data = super().clean()
        college = self.user_college or cleaned_data.get("college")
        roll_no = cleaned_data.get("roll_no")
        course = cleaned_data.get("course")
        batch = cleaned_data.get("batch")
        new_batch_number = cleaned_data.get("new_batch_number")

        if self.user_college:
            cleaned_data["college"] = self.user_college

        if college and roll_no:
            duplicate_roll = Student.objects.filter(college=college, roll_no=roll_no)
            if self.instance.pk:
                duplicate_roll = duplicate_roll.exclude(pk=self.instance.pk)
            if duplicate_roll.exists():
                self.add_error("roll_no", "This roll number already exists for the selected college.")

        if college and course and course.college_id != college.id:
            self.add_error("course", "Course must belong to the selected college.")

        if college and batch and batch.college_id != college.id:
            self.add_error("batch", "Batch must belong to the selected college.")

        if course and batch and batch.course_id != course.id:
            self.add_error("batch", "Batch must belong to the selected course.")

        if not batch and not new_batch_number:
            self.add_error("batch", "Select an existing batch or enter a new batch number.")

        if new_batch_number and not course:
            self.add_error("new_batch_number", "Select a course before creating a new batch.")

        if college and course and new_batch_number:
            batch_name = f"{course.name} - Batch {new_batch_number}"
            existing_batch = Batch.objects.filter(college=college, course=course, name__iexact=batch_name).first()
            if existing_batch:
                cleaned_data["batch"] = existing_batch

        return cleaned_data

    def save(self, commit=True):
        student = super().save(commit=False)
        if self.user_college:
            student.college = self.user_college
        new_batch_number = self.cleaned_data.get("new_batch_number")
        if new_batch_number and self.cleaned_data.get("course"):
            batch_name = f"{self.cleaned_data['course'].name} - Batch {new_batch_number}"
            batch, _ = Batch.objects.get_or_create(
                college=student.college,
                course=self.cleaned_data["course"],
                name=batch_name,
                defaults={"status": Batch.STATUS_ACTIVE},
            )
            student.batch = batch
        if commit:
            student.save()
            self.save_m2m()
        return student
