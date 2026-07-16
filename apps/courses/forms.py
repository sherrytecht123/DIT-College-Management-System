from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from .models import Course


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["college", "name", "duration", "total_fee", "description", "status"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {
            "total_fee": "Total Fee",
        }

    def __init__(self, *args, user_college=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_college = user_college

        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()

        if user_college:
            self.fields.pop("college")

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()
        if not name:
            raise ValidationError("Course name is required.")
        return name

    def clean_total_fee(self):
        total_fee = self.cleaned_data.get("total_fee")
        if total_fee is not None and total_fee < Decimal("0.00"):
            raise ValidationError("Total fee cannot be negative.")
        return total_fee

    def save(self, commit=True):
        course = super().save(commit=False)
        if self.user_college:
            course.college = self.user_college
        if commit:
            course.save()
        return course
