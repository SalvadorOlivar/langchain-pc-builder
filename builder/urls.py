from django.urls import path

from . import views

urlpatterns = [
    path("", views.build_view, name="build"),
    path("refine/", views.refine_view, name="refine"),
]
