from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("search/", views.global_search, name="global_search"),
    path("dashboard/", views.dashboard, name="dashboard"),
]
