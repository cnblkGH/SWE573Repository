from django.urls import path

from . import views

urlpatterns = [
    path("crafts/<int:pk>/report/", views.report_craft, name="report_craft"),
    path("stories/<int:pk>/report/", views.report_story, name="report_story"),
    path("comments/<int:pk>/report/", views.report_comment, name="report_comment"),
]
