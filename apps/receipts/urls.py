from django.urls import path

from . import views


app_name = "receipts"

urlpatterns = [
    path("", views.receipt_list, name="list"),
    path("bulk-delete/", views.receipt_bulk_delete, name="bulk_delete"),
    path("<int:pk>/", views.receipt_detail, name="detail"),
    path("<int:pk>/print/", views.receipt_print, name="print"),
]
