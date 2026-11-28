# AI output 15: photo storage in the database (#30)

The AI assistant's explanations and code snippets for #30, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 15.

# Part 1: what the issue needs

## 1. Why a storage class

Django never writes uploaded files itself. Every `FileField` / `ImageField` hands the file to a **storage** object, and asks the same object for the file's URL and to delete it. The default storage is `FileSystemStorage` (files in `MEDIA_ROOT`). Swap the storage in settings and every photo goes somewhere else, without touching the models, forms or views.

That only works because the code follows the Photos rules from the architecture doc: it only ever uses `photo.image.url`, `photo.image.open()` and `photo.image.delete()`, never `MEDIA_ROOT` or `os.remove()`. Worth checking once with a search before starting: there is no `MEDIA_ROOT` or `.path` use outside settings and tests.

## 2. The table

A `StoredFile` model: `name` (unique, it's the file's path like `crafts/12/3f9a….jpg`), `content` (`BinaryField`), `size` and `created_at`. Put it in its own small app (`filestore`), because it belongs to the storage, not to crafts: the data model already says it isn't part of the ER diagram for that reason.

The photos are at most 1600 px JPEGs (#25), usually 200–500 KB, so a few hundred of them fit comfortably in a small database. That's why resizing was required, not optional.

## 3. The storage class

Subclass `django.core.files.storage.Storage` and implement the methods Django calls:

- `_save(name, content)`: read the content (`chunks()`, from the start) and create a row. Return the name
- `_open(name, mode)`: load the row and return a `ContentFile` with the bytes. A missing name raises `FileNotFoundError`, like the disk storage
- `exists(name)`, `delete(name)`, `size(name)`
- `url(name)`: `MEDIA_URL` + the name, made URL-safe with `filepath_to_uri()`

`Storage.save()` (not `_save`) already calls `get_available_name()`, which uses `exists()` to add a random suffix when the name is taken. So uploads never overwrite each other, as long as `exists()` is right.

On PostgreSQL a `BinaryField` comes back as a `memoryview`; wrap it in `bytes()`.

Decorate the class with `@deconstructible`, so Django can reference it in migrations if a field ever names it.

Import the model inside the methods, not at the top: the storage class is imported while settings and apps are still loading, and importing a model that early fails with "Apps aren't loaded yet".

## 4. Serving the files

On the disk, development uses `static()` in the URLs, which only works with `DEBUG=True`. For the database there must be a real view at `media/<path>`:

- look the name up; 404 if it's not there
- **only serve image types** (jpg, png). The table could in theory hold anything, and serving an uploaded `.html` from your own domain would be a way to run someone's script on your site. Pick the content type from a fixed list by extension, never from the stored data
- `Cache-Control: public, max-age=31536000, immutable`: every photo has a unique name that never changes (a new photo gets a new name), so browsers can keep it for a year without asking again. Each image is read from the database once per browser
- `X-Content-Type-Options: nosniff`: the browser uses the content type we send and doesn't guess
- GET and HEAD only (`@require_safe`)

## 5. One setting

`MEDIA_STORAGE` in the environment, like `DATABASE_URL` (TD-03):

- `filesystem` (the default, so nothing changes in development) → `FileSystemStorage`
- `database` → `DatabaseStorage`
- anything else: stop at start-up with `ImproperlyConfigured` and a clear message. A typo shouldn't silently fall back to the disk on the server, where the photos would then vanish on the next redeploy

Django 4.2+ sets storages with `STORAGES = {"default": {...}, "staticfiles": {...}}`. When you set `STORAGES`, give `staticfiles` too, or static files lose their storage.

The URLs follow the same setting: the database view when it's `database`, the development `static()` route when it's `filesystem`. Never both.

Put the mapping from the setting to the class in a tiny module with no models in it (`filestore/backends.py`), so `settings.py` can import it and it can be tested on its own.

## 6. Not in the admin

Don't register `StoredFile` in the admin. Its rows are managed through the photos; editing one by hand would break the photo that points to it.

## 7. Tests

- the setting: both values give the right class, an unknown one raises `ImproperlyConfigured`
- the storage on its own: save and read back, size, two saves with the same name give two files, delete (also twice), a missing name, the URL
- the view (with a test URL module that includes it, since the real URLs depend on the setting at start-up): the bytes, the content type, the cache and `nosniff` headers, `Content-Length`, 404 for a missing file, 404 for `.html` and `.txt`, HEAD fine and POST 405
- the whole path with `override_settings(STORAGES=...)` set to the database storage: a photo uploaded through the craft form ends up in `StoredFile`, resized, nothing on the disk, its URL serves the image; the craft page and the map data use that URL; deleting a photo and a craft removes the stored files (the `post_delete` signal from #15 already calls `image.delete()`)

Changing `STORAGES` with `override_settings` works: Django resets `default_storage` when that setting changes.

To run the whole existing test suite against the database storage too, set `MEDIA_STORAGE=database` in the environment for one run.

# Part 2: snippets while building

## 8. The storage

```python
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

    def url(self, name):
        return urljoin(settings.MEDIA_URL, filepath_to_uri(name))
```

## 9. The view

```python
CONTENT_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


@require_safe
def serve_stored_file(request, name):
    content_type = CONTENT_TYPES.get(PurePosixPath(name).suffix.lower())
    if content_type is None:
        raise Http404("Not an image.")
    stored = StoredFile.objects.filter(name=name).first()
    if stored is None:
        raise Http404("No such file.")
    response = HttpResponse(bytes(stored.content), content_type=content_type)
    response["Cache-Control"] = "public, max-age=31536000, immutable"
    response["X-Content-Type-Options"] = "nosniff"
    return response
```

## 10. Settings and URLs

```python
MEDIA_STORAGE = os.environ.get("MEDIA_STORAGE", "filesystem")

STORAGES = {
    "default": {"BACKEND": media_backend(MEDIA_STORAGE)},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
```

```python
if settings.MEDIA_STORAGE == "database":
    urlpatterns += [path(f"{settings.MEDIA_URL.lstrip('/')}<path:name>", serve_stored_file)]
else:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

## 11. Running the existing tests on the database storage (PowerShell)

```
$env:MEDIA_STORAGE = "database"
python manage.py test
Remove-Item Env:MEDIA_STORAGE
```

`load_dotenv()` doesn't overwrite variables that are already set, so this one wins over `.env` for that run.
