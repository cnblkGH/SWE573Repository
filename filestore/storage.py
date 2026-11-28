from urllib.parse import urljoin

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible
from django.utils.encoding import filepath_to_uri


def stored_files():
    from .models import StoredFile

    return StoredFile.objects


@deconstructible
class DatabaseStorage(Storage):
    def _open(self, name, mode="rb"):
        stored = stored_files().filter(name=name).first()
        if stored is None:
            raise FileNotFoundError(f"No stored file named {name!r}.")
        return ContentFile(bytes(stored.content), name=name)

    def _save(self, name, content):
        if hasattr(content, "seek"):
            content.seek(0)
        data = b"".join(content.chunks())
        stored_files().create(name=name, content=data, size=len(data))
        return name

    def exists(self, name):
        return stored_files().filter(name=name).exists()

    def delete(self, name):
        stored_files().filter(name=name).delete()

    def size(self, name):
        size = stored_files().filter(name=name).values_list("size", flat=True).first()
        if size is None:
            raise FileNotFoundError(f"No stored file named {name!r}.")
        return size

    def url(self, name):
        return urljoin(settings.MEDIA_URL, filepath_to_uri(name))
