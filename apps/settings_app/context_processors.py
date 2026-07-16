from .utils import college_initials, get_or_create_college_settings, get_user_college


def college_profile(request):
    user = getattr(request, "user", None)
    college = get_user_college(user) if user and user.is_authenticated else get_user_college(user)
    return {
        "app_college": college,
        "app_college_settings": get_or_create_college_settings(college),
        "app_college_initials": college_initials(college),
    }
