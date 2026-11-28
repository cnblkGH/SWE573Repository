from django.urls import include, path

from .views import serve_stored_file

urlpatterns = [
    path("media/<path:name>", serve_stored_file, name="stored_file"),
    path("", include("config.urls")),
]
