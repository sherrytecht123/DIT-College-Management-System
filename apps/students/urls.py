from django.urls import path

from . import views


app_name = "students"

urlpatterns = [
    path("", views.student_list, name="list"),
    path("bulk-delete/", views.student_bulk_delete, name="bulk_delete"),
    path("add/", views.student_add, name="add"),
    path("<int:pk>/", views.student_detail, name="detail"),
    path("<int:pk>/edit/", views.student_edit, name="edit"),
    path("<int:pk>/delete/", views.student_delete, name="delete"),
]
