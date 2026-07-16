from django.urls import path

from . import views


app_name = "payments"

urlpatterns = [
    path("api/batches/", views.api_batches, name="api_batches"),
    path("api/students/", views.api_students, name="api_students"),
    path("", views.payment_list, name="list"),
    path("bulk-delete/", views.payment_bulk_delete, name="bulk_delete"),
    path("add/", views.payment_add, name="add"),
    path("<int:pk>/", views.payment_detail, name="detail"),
    path("<int:pk>/edit/", views.payment_edit, name="edit"),
    path("<int:pk>/delete/", views.payment_delete, name="delete"),
]
