from django.core.exceptions import ImproperlyConfigured

MEDIA_BACKENDS = {
    "filesystem": "django.core.files.storage.FileSystemStorage",
    "database": "filestore.storage.DatabaseStorage",
}


def media_backend(value):
    if value not in MEDIA_BACKENDS:
        choices = ", ".join(MEDIA_BACKENDS)
        raise ImproperlyConfigured(f"MEDIA_STORAGE must be one of: {choices} (it is {value!r}).")
    return MEDIA_BACKENDS[value]
