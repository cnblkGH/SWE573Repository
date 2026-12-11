from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_safe

OPENAPI_FILE = settings.BASE_DIR / "deliverables" / "openapi.yaml"


def csrf_failure(request, reason=""):
    return render(
        request,
        "403_csrf.html",
        {"reason": reason if settings.DEBUG else ""},
        status=403,
    )


@require_safe
@ensure_csrf_cookie
def api_docs(request):
    return render(request, "api_docs.html")


@require_safe
def openapi_schema(request):
    return HttpResponse(OPENAPI_FILE.read_bytes(), content_type="application/yaml; charset=utf-8")
