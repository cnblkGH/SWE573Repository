from django.conf import settings
from django.shortcuts import render


def csrf_failure(request, reason=""):
    return render(
        request,
        "403_csrf.html",
        {"reason": reason if settings.DEBUG else ""},
        status=403,
    )
