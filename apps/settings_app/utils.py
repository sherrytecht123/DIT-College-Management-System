from django.core.exceptions import ObjectDoesNotExist

from apps.colleges.models import College

from .models import CollegeSetting


def get_user_college(user):
    if user.is_authenticated and not user.is_superuser:
        try:
            if user.profile.college_id:
                return user.profile.college
        except ObjectDoesNotExist:
            pass
    return College.objects.order_by("id").first()


def get_or_create_college_settings(college):
    if not college:
        return None
    settings, _ = CollegeSetting.objects.get_or_create(college=college)
    return settings


def college_initials(college):
    if not college:
        return "NC"
    source = college.short_name or college.name
    words = [word[0] for word in source.split() if word]
    return "".join(words[:2]).upper() or "NC"
