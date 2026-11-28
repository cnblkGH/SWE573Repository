import os
import shutil
import tempfile

from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from craft1.models import Craft, Photo
from craft1.test_craft_form import CraftFormTestBase, make_image

from .backends import media_backend
from .models import StoredFile
from .storage import DatabaseStorage

DATABASE_STORAGES = {
    "default": {"BACKEND": "filestore.storage.DatabaseStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}


class MediaBackendTests(SimpleTestCase):
    def test_known_values(self):
        self.assertEqual(media_backend("filesystem"), "django.core.files.storage.FileSystemStorage")
        self.assertEqual(media_backend("database"), "filestore.storage.DatabaseStorage")

    def test_unknown_value_is_refused(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "MEDIA_STORAGE must be one of"):
            media_backend("s3")


class DatabaseStorageTests(TestCase):
    def setUp(self):
        self.storage = DatabaseStorage()

    def test_save_and_read_back(self):
        name = self.storage.save("crafts/1/a.jpg", ContentFile(b"jpeg bytes"))
        self.assertEqual(name, "crafts/1/a.jpg")
        self.assertTrue(self.storage.exists(name))
        self.assertEqual(self.storage.size(name), 10)
        with self.storage.open(name) as file:
            self.assertEqual(file.read(), b"jpeg bytes")

    def test_names_are_never_overwritten(self):
        first = self.storage.save("crafts/1/a.jpg", ContentFile(b"first"))
        second = self.storage.save("crafts/1/a.jpg", ContentFile(b"second"))
        self.assertNotEqual(first, second)
        with self.storage.open(first) as file:
            self.assertEqual(file.read(), b"first")
        self.assertEqual(StoredFile.objects.count(), 2)

    def test_delete(self):
        name = self.storage.save("crafts/1/a.jpg", ContentFile(b"x"))
        self.storage.delete(name)
        self.assertFalse(self.storage.exists(name))
        self.storage.delete(name)

    def test_missing_file(self):
        self.assertFalse(self.storage.exists("nope.jpg"))
        with self.assertRaises(FileNotFoundError):
            self.storage.open("nope.jpg")
        with self.assertRaises(FileNotFoundError):
            self.storage.size("nope.jpg")

    def test_url(self):
        self.assertEqual(self.storage.url("crafts/1/a b.jpg"), "/media/crafts/1/a%20b.jpg")


@override_settings(ROOT_URLCONF="filestore.test_urls")
class ServeViewTests(TestCase):
    def setUp(self):
        self.storage = DatabaseStorage()

    def test_serves_the_image_with_cache_headers(self):
        name = self.storage.save("crafts/1/a.jpg", ContentFile(b"jpeg bytes"))
        response = self.client.get(f"/media/{name}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"jpeg bytes")
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertEqual(response["Cache-Control"], "public, max-age=31536000, immutable")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Content-Length"], "10")

    def test_png(self):
        name = self.storage.save("crafts/1/a.png", ContentFile(b"png bytes"))
        self.assertEqual(self.client.get(f"/media/{name}")["Content-Type"], "image/png")

    def test_missing_file_is_404(self):
        self.assertEqual(self.client.get("/media/crafts/1/nope.jpg").status_code, 404)

    def test_other_types_are_not_served(self):
        self.storage.save("page.html", ContentFile(b"<script>alert(1)</script>"))
        self.storage.save("notes.txt", ContentFile(b"text"))
        self.assertEqual(self.client.get("/media/page.html").status_code, 404)
        self.assertEqual(self.client.get("/media/notes.txt").status_code, 404)

    def test_only_get_and_head(self):
        name = self.storage.save("crafts/1/a.jpg", ContentFile(b"x"))
        self.assertEqual(self.client.head(f"/media/{name}").status_code, 200)
        self.assertEqual(self.client.post(f"/media/{name}").status_code, 405)


@override_settings(STORAGES=DATABASE_STORAGES, ROOT_URLCONF="filestore.test_urls")
class PhotosInTheDatabaseTests(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.empty_media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.empty_media, ignore_errors=True)
        self.client.force_login(self.owner)

    def files_on_disk(self):
        return [name for _, _, names in os.walk(self.empty_media) for name in names]

    def test_uploaded_photo_is_stored_in_the_database(self):
        with self.settings(MEDIA_ROOT=self.empty_media):
            photo_file = make_image("big.png", size=(2000, 1000), image_format="PNG")
            self.client.post(reverse("craft_add"), self.form_data(**{"photos-0-image": photo_file}))
        photo = Photo.objects.get()
        stored = StoredFile.objects.get(name=photo.image.name)
        self.assertTrue(stored.name.endswith(".jpg"))
        self.assertEqual(self.files_on_disk(), [])
        response = self.client.get(photo.image.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/jpeg")
        with photo.image.open("rb") as file, Image.open(file) as image:
            self.assertEqual(image.size, (1600, 800))

    def test_photo_url_on_the_craft_page_and_in_the_map_data(self):
        self.client.post(reverse("craft_add"), self.form_data())
        photo = Photo.objects.get()
        page = self.client.get(photo.craft.get_absolute_url())
        self.assertContains(page, photo.image.url)
        data = self.client.get(reverse("craft_map_data")).json()
        self.assertEqual(data["crafts"][0]["photo"], photo.image.url)
        self.assertTrue(photo.image.url.startswith("/media/crafts/"))

    def test_deleting_a_photo_deletes_the_stored_file(self):
        craft = self.make_craft()
        photo = self.make_photo(craft)
        name = photo.image.name
        self.assertTrue(StoredFile.objects.filter(name=name).exists())
        photo.delete()
        self.assertFalse(StoredFile.objects.filter(name=name).exists())

    def test_deleting_a_craft_deletes_its_stored_files(self):
        craft = self.make_craft()
        names = [self.make_photo(craft).image.name, self.make_photo(craft).image.name]
        Craft.objects.get(pk=craft.pk).delete()
        self.assertFalse(StoredFile.objects.filter(name__in=names).exists())

    def test_default_storage_is_the_database(self):
        name = default_storage.save("crafts/x/check.jpg", ContentFile(b"x"))
        self.assertTrue(StoredFile.objects.filter(name=name).exists())
