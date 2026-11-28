from pathlib import PurePosixPath

from django.http import Http404, HttpResponse
from django.views.decorators.http import require_safe

from .models import StoredFile

CONTENT_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


@require_safe
def serve_stored_file(request, name):
    content_type = CONTENT_TYPES.get(PurePosixPath(name).suffix.lower())
    if content_type is None:
        raise Http404("Not an image.")
    stored = StoredFile.objects.filter(name=name).first()
    if stored is None:
        raise Http404("No such file.")
    response = HttpResponse(bytes(stored.content), content_type=content_type)
    response["Content-Length"] = str(stored.size)
    response["Cache-Control"] = "public, max-age=31536000, immutable"
    response["X-Content-Type-Options"] = "nosniff"
    return response
