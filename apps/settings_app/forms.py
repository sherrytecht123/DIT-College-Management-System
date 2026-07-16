from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordChangeForm

from apps.accounts.models import UserProfile
from apps.colleges.models import College

from .models import CollegeSetting


class StyledFormMixin:
    def style_fields(self):
        for field in self.fields.values():
            base = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            if isinstance(field.widget, forms.CheckboxInput):
                base = "form-check-input"
            field.widget.attrs["class"] = f"{field.widget.attrs.get('class', '')} {base}".strip()


class CollegeProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = College
        fields = [
            "name",
            "short_name",
            "subtitle",
            "logo",
            "address",
            "phone",
            "email",
            "website",
            "principal_name",
            "registration_number",
            "status",
        ]
        labels = {
            "name": "College Name",
            "short_name": "Short Name",
            "principal_name": "Principal Name",
            "registration_number": "Registration Number",
        }
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if logo and hasattr(logo, "content_type") and not logo.content_type.startswith("image/"):
            raise forms.ValidationError("Upload a valid image file.")
        return logo


class AdminUserForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ["first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class AdminProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ["phone", "profile_image"]
        labels = {"profile_image": "Profile Image"}
        widgets = {"profile_image": forms.FileInput()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()

    def clean_profile_image(self):
        image = self.cleaned_data.get("profile_image")
        if image and hasattr(image, "content_type") and not image.content_type.startswith("image/"):
            raise forms.ValidationError("Upload a valid image file.")
        return image


class StyledPasswordChangeForm(StyledFormMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class ReceiptSettingsForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = CollegeSetting
        fields = [
            "receipt_prefix",
            "receipt_footer_text",
            "currency_symbol",
            "show_logo_on_receipt",
            "show_signature_line",
            "receipt_paper_size",
        ]
        labels = {
            "receipt_prefix": "Receipt Prefix",
            "receipt_footer_text": "Receipt Footer Text",
            "currency_symbol": "Currency Symbol",
            "show_logo_on_receipt": "Show Logo on Receipt",
            "show_signature_line": "Show Signature Line",
            "receipt_paper_size": "Receipt Paper Size",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()
