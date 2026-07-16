from django import forms
from django.db.models import Count
from django.utils import timezone

from apps.batches.models import Batch
from apps.courses.models import Course
from apps.students.models import Student

from .models import Attendance


class AttendanceFilterForm(forms.Form):
    q = forms.CharField(required=False, label="", widget=forms.TextInput(attrs={"placeholder": "Search roll no, student name, father name, phone, CNIC..."}))
    course = forms.ModelChoiceField(queryset=Course.objects.none(), required=False)
    batch = forms.ModelChoiceField(queryset=Batch.objects.none(), required=False)
    date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    status = forms.ChoiceField(required=False, choices=[("", "All statuses")] + Attendance.STATUS_CHOICES)

    def __init__(self, *args, user_college=None, **kwargs):
        super().__init__(*args, **kwargs)
        courses = Course.objects.order_by("name")
        batches = Batch.objects.select_related("course").annotate(student_count=Count("students", distinct=True)).order_by("-start_date", "name")
        if user_college:
            courses = courses.filter(college=user_college)
            batches = batches.filter(college=user_college)
        self.fields["course"].queryset = courses
        self.fields["batch"].queryset = batches
        self._style_fields()

    def _style_fields(self):
        for name, field in self.fields.items():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            if name == "q":
                base_class = "dashboard-search"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()


class AttendanceSelectionForm(forms.Form):
    course = forms.ModelChoiceField(queryset=Course.objects.none(), required=True)
    batch = forms.ModelChoiceField(queryset=Batch.objects.none(), required=True)
    date = forms.DateField(required=True, initial=timezone.localdate, widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, user_college=None, **kwargs):
        super().__init__(*args, **kwargs)
        courses = Course.objects.order_by("name")
        batches = Batch.objects.select_related("course").annotate(student_count=Count("students", distinct=True)).order_by("-start_date", "name")
        if user_college:
            courses = courses.filter(college=user_college)
            batches = batches.filter(college=user_college)
        self.fields["course"].queryset = courses

        selected_course_id = self.data.get("course") if self.is_bound else self.initial.get("course")
        if selected_course_id:
            batches = batches.filter(course_id=selected_course_id)
        else:
            batches = batches.none()
        self.fields["batch"].queryset = batches

        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()

    def clean(self):
        cleaned_data = super().clean()
        course = cleaned_data.get("course")
        batch = cleaned_data.get("batch")
        if course and batch and batch.course_id != course.id:
            self.add_error("batch", "Batch must belong to the selected course.")
        return cleaned_data


class AttendanceEditForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ["date", "status", "remarks"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "remarks": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()

    def clean_date(self):
        date = self.cleaned_data["date"]
        student = self.instance.student
        duplicate = Attendance.objects.filter(student=student, date=date)
        if self.instance.pk:
            duplicate = duplicate.exclude(pk=self.instance.pk)
        if duplicate.exists():
            raise forms.ValidationError("Attendance already exists for this student on this date.")
        return date


class BatchReportForm(forms.Form):
    course = forms.ModelChoiceField(queryset=Course.objects.none(), required=False)
    batch = forms.ModelChoiceField(queryset=Batch.objects.none(), required=False)
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, user_college=None, **kwargs):
        super().__init__(*args, **kwargs)
        courses = Course.objects.order_by("name")
        batches = Batch.objects.select_related("course").annotate(student_count=Count("students", distinct=True)).order_by("-start_date", "name")
        if user_college:
            courses = courses.filter(college=user_college)
            batches = batches.filter(college=user_college)
        self.fields["course"].queryset = courses
        self.fields["batch"].queryset = batches
        for field in self.fields.values():
            base_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base_class}".strip()
