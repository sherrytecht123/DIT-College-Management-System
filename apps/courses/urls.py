from django.urls import path

from . import views


app_name = "courses"

urlpatterns = [
    path("", views.course_list, name="list"),
    path("bulk-delete/", views.course_bulk_delete, name="bulk_delete"),
    path("add/", views.course_add, name="add"),
    path("<int:pk>/", views.course_detail, name="detail"),
    path("<int:pk>/edit/", views.course_edit, name="edit"),
    path("<int:pk>/delete/", views.course_delete, name="delete"),
]
