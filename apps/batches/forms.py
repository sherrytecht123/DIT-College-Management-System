import re

from django import forms

from apps.courses.models import Course

from .models import Batch


class BatchForm(forms.ModelForm):
    batch_number = forms.IntegerField(
        label="Batch Number",
        required=False,
        min_value=1,
        widget=forms.NumberInput(attrs={"placeholder": "Example: 14"}),
        help_text="Enter any batch number. The name will become Course Name - Batch Number.",
    )

    class Meta:
        model = Batch
        fields = ["college", "course", "batch_number", "name", "start_date", "end_date", "timing", "status"]
        labels = {
            "name": "Custom Batch Name",
        }
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, user_college=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_college = user_college

        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()

        self.fields["name"].required = False
        self.fields["name"].widget.attrs["placeholder"] = "Optional custom name"
        self.fields["name"].help_text = "Use this only for a custom batch name. Batch Number is usually enough."

        if user_college:
            self.fields.pop("college")
            self.fields["course"].queryset = Course.objects.filter(college=user_college).order_by("name")
        else:
            self.fields["course"].queryset = Course.objects.select_related("college").order_by("college__name", "name")

        if self.instance and self.instance.pk:
            self.fields["batch_number"].initial = self._batch_number_from_name(self.instance.name)

        self.order_fields(["college", "course", "batch_number", "name", "start_date", "end_date", "timing", "status"])

    def _batch_number_from_name(self, name):
        match = re.search(r"Batch\s+(\d+)\s*$", name or "", re.IGNORECASE)
        return int(match.group(1)) if match else None

    def clean(self):
        cleaned_data = super().clean()
        college = self.user_college or cleaned_data.get("college")
        course = cleaned_data.get("course")
        batch_number = cleaned_data.get("batch_number")
        name = (cleaned_data.get("name") or "").strip()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")

        if self.user_college:
            cleaned_data["college"] = self.user_college

        if batch_number:
            if course:
                name = f"{course.name} - Batch {batch_number}"
            else:
                name = f"Batch {batch_number}"

        if not name:
            self.add_error("batch_number", "Enter a batch number or enter a custom batch name.")
        else:
            cleaned_data["name"] = name

        if college and course and course.college_id != college.id:
            self.add_error("course", "Course must belong to the selected college.")

        if start_date and end_date and end_date < start_date:
            self.add_error("end_date", "End date cannot be earlier than start date.")

        if college and course and name:
            duplicates = Batch.objects.filter(college=college, course=course, name__iexact=name)
            if self.instance and self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error("batch_number", "This batch already exists for the selected course.")

        return cleaned_data

    def save(self, commit=True):
        batch = super().save(commit=False)
        if self.user_college:
            batch.college = self.user_college
        if commit:
            batch.save()
        return batch
