from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from apps.batches.models import Batch
from apps.courses.models import Course

from .models import FeeStructure


class FeeStructureForm(forms.ModelForm):
    fee_fields = ["admission_fee", "tuition_fee", "examination_fee", "registration_fee", "other_fee"]

    class Meta:
        model = FeeStructure
        fields = [
            "college",
            "course",
            "batch",
            "admission_fee",
            "tuition_fee",
            "examination_fee",
            "registration_fee",
            "other_fee",
        ]
        labels = {
            "batch": "Batch",
            "admission_fee": "Admission Fee",
            "tuition_fee": "Tuition Fee",
            "examination_fee": "Examination Fee",
            "registration_fee": "Registration Fee",
            "other_fee": "Other Fee",
        }

    def __init__(self, *args, user_college=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_college = user_college
        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()
        for name in self.fee_fields:
            self.fields[name].required = False
            self.fields[name].widget.attrs.setdefault("step", "0.01")

        self.fields["batch"].required = True
        selected_course_id = self.data.get("course") if self.is_bound else None
        if self.instance.pk and self.instance.course_id:
            selected_course_id = selected_course_id or self.instance.course_id

        if user_college:
            self.fields.pop("college")
            self.fields["course"].queryset = Course.objects.filter(college=user_college).order_by("name")
            batches = Batch.objects.filter(college=user_college).order_by("-start_date", "name")
        else:
            self.fields["course"].queryset = Course.objects.select_related("college").order_by("college__name", "name")
            batches = Batch.objects.select_related("college", "course").order_by("college__name", "course__name", "-start_date", "name")

        if selected_course_id:
            batches = batches.filter(course_id=selected_course_id)
        elif not self.instance.pk:
            batches = batches.none()
        self.fields["batch"].queryset = batches

    def clean(self):
        cleaned_data = super().clean()
        college = self.user_college or cleaned_data.get("college")
        course = cleaned_data.get("course")
        batch = cleaned_data.get("batch")
        if self.user_college:
            cleaned_data["college"] = self.user_college
        if college and course and course.college_id != college.id:
            self.add_error("course", "Course must belong to the selected college.")
        if college and batch and batch.college_id != college.id:
            self.add_error("batch", "Batch must belong to the selected college.")
        if course and batch and batch.course_id != course.id:
            self.add_error("batch", "Batch must belong to the selected course.")
        if college and course and batch:
            duplicate = FeeStructure.objects.filter(college=college, course=course, batch=batch)
            if self.instance.pk:
                duplicate = duplicate.exclude(pk=self.instance.pk)
            if duplicate.exists():
                self.add_error("batch", "A fee structure already exists for this course and batch.")
        for name in self.fee_fields:
            value = cleaned_data.get(name)
            if value in (None, ""):
                cleaned_data[name] = Decimal("0.00")
            elif value < Decimal("0.00"):
                self.add_error(name, "Fee value cannot be negative.")
        return cleaned_data

    def save(self, commit=True):
        fee = super().save(commit=False)
        if self.user_college:
            fee.college = self.user_college
        if commit:
            fee.save()
        return fee
