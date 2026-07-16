from django.urls import path

from . import views


app_name = "reports"

urlpatterns = [
    path("", views.report_dashboard, name="dashboard"),
    path("students/", views.student_report, name="students"),
    path("students/print/", views.student_report_print, name="students_print"),
    path("students/export/", views.student_report_export, name="students_export"),
    path("fees/", views.fee_report, name="fees"),
    path("fees/print/", views.fee_report_print, name="fees_print"),
    path("fees/export/", views.fee_report_export, name="fees_export"),
    path("dues/", views.due_report, name="dues"),
    path("dues/print/", views.due_report_print, name="dues_print"),
    path("dues/export/", views.due_report_export, name="dues_export"),
    path("attendance/", views.attendance_report, name="attendance"),
    path("attendance/print/", views.attendance_report_print, name="attendance_print"),
    path("attendance/export/", views.attendance_report_export, name="attendance_export"),
    path("batches/", views.batch_report, name="batches"),
    path("batches/print/", views.batch_report_print, name="batches_print"),
    path("batches/export/", views.batch_report_export, name="batches_export"),
    path("courses/", views.course_report, name="courses"),
    path("courses/print/", views.course_report_print, name="courses_print"),
    path("courses/export/", views.course_report_export, name="courses_export"),
]
