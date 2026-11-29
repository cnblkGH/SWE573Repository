from django.core.exceptions import SuspiciousOperation
from django.urls import include, path


def crash(request):
    raise RuntimeError("Test crash for the 500 page")


def bad_request(request):
    raise SuspiciousOperation("Test bad request")


urlpatterns = [
    path("test-crash/", crash),
    path("test-bad-request/", bad_request),
    path("", include("config.urls")),
]
