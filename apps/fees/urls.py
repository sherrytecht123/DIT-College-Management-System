from django.urls import path

from . import views


app_name = "fees"

urlpatterns = [
    path("api/batches/", views.api_batches, name="api_batches"),
    path("", views.fee_list, name="list"),
    path("bulk-delete/", views.fee_bulk_delete, name="bulk_delete"),
    path("add/", views.fee_add, name="add"),
    path("<int:pk>/", views.fee_detail, name="detail"),
    path("<int:pk>/edit/", views.fee_edit, name="edit"),
    path("<int:pk>/delete/", views.fee_delete, name="delete"),
]
