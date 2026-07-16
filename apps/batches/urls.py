from django.urls import path

from . import views


app_name = "batches"

urlpatterns = [
    path("", views.batch_list, name="list"),
    path("bulk-delete/", views.batch_bulk_delete, name="bulk_delete"),
    path("add/", views.batch_add, name="add"),
    path("<int:pk>/", views.batch_detail, name="detail"),
    path("<int:pk>/edit/", views.batch_edit, name="edit"),
    path("<int:pk>/delete/", views.batch_delete, name="delete"),
]
