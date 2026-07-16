from django.urls import path

from . import views


app_name = "attendance"

urlpatterns = [
    path("api/batches/", views.api_batches, name="api_batches"),
    path("api/students/", views.api_students, name="api_students"),
    path("", views.attendance_list, name="list"),
    path("bulk-delete/", views.attendance_bulk_delete, name="bulk_delete"),
    path("mark/", views.attendance_mark, name="mark"),
    path("batch-report/", views.batch_report, name="batch_report"),
    path("<int:pk>/edit/", views.attendance_edit, name="edit"),
    path("<int:pk>/delete/", views.attendance_delete, name="delete"),
]
