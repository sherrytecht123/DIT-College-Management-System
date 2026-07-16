from django import template


register = template.Library()


@register.filter
def file_exists(field_file):
    if not field_file:
        return False
    name = getattr(field_file, "name", "")
    storage = getattr(field_file, "storage", None)
    if not name or not storage:
        return False
    try:
        return storage.exists(name)
    except Exception:
        return False
