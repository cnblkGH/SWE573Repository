import shutil
import tempfile
from io import BytesIO
from unittest.mock import patch

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Category, Craft, Material, Photo
from .tests import CraftTestBase

TEMP_MEDIA = tempfile.mkdtemp()


def management(prefix, total=0, initial=0):
    return {
        f"{prefix}-TOTAL_FORMS": str(total),
        f"{prefix}-INITIAL_FORMS": str(initial),
        f"{prefix}-MIN_NUM_FORMS": "0",
        f"{prefix}-MAX_NUM_FORMS": "1000",
    }


def make_image(name="photo.jpg", size=(120, 80), image_format="JPEG"):
    buffer = BytesIO()
    Image.new("RGB", size, "red").save(buffer, format=image_format)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=f"image/{image_format.lower()}")


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class CraftFormTestBase(CraftTestBase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        super().setUp()
        self.material, _ = Material.objects.get_or_create(name="Clay")

    def form_data(self, **extra):
        data = {
            "name": "Iznik Tile",
            "description": "A painted tile",
            "maker_name": "",
            "how_made": "Painted and fired",
            "technique_names": "",
            "tool_names": "",
            "materials": [self.material.pk],
            "culture": "Ottoman Iznik",
            "category": self.category.pk,
            "country": "TR",
            "size": "",
            "year_precision": "",
            "year_from": "",
            "year_to": "",
            "century": "",
            "latitude": "40.429100",
            "longitude": "29.721000",
            "location_precision": "exact",
            "region_name": "",
            "photos-TOTAL_FORMS": "3",
            "photos-INITIAL_FORMS": "0",
            "photos-MIN_NUM_FORMS": "0",
            "photos-MAX_NUM_FORMS": "10",
            "photos-0-image": make_image(),
            "photos-0-alt_text": "A blue and white tile",
            "photos-0-caption": "",
            "new_materials": "",
            "new_category": "",
        }
        for prefix in ["parts", "sources", "attributes", "measurements"]:
            data.update(management(prefix))
        data.update(extra)
        return data

    def edit_data(self, photos, **extra):
        data = self.form_data()
        for key in [key for key in data if key.startswith("photos-")]:
            del data[key]
        data.update({
            "photos-TOTAL_FORMS": str(len(photos)),
            "photos-INITIAL_FORMS": str(len(photos)),
            "photos-MIN_NUM_FORMS": "0",
            "photos-MAX_NUM_FORMS": "10",
        })
        for number, photo in enumerate(photos):
            data[f"photos-{number}-id"] = str(photo.pk)
            data[f"photos-{number}-alt_text"] = photo.alt_text
            data[f"photos-{number}-caption"] = ""
        data.update(extra)
        return data

    def make_photo(self, craft, alt_text="A kilim"):
        return Photo.objects.create(craft=craft, image=make_image(), alt_text=alt_text)


class AddCraftTests(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)
        self.url = reverse("craft_add")

    def test_visitor_is_sent_to_log_in(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.url}')

    def test_form_page(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'enctype="multipart/form-data" novalidate')
        self.assertContains(response, 'id="location-map"')
        self.assertContains(response, 'id="use-centre"')
        self.assertContains(response, 'for="id_photos-0-alt_text"')

    def test_header_links_to_the_form(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{self.url}"')

    def test_craft_is_saved_with_the_user_as_author(self):
        response = self.client.post(self.url, self.form_data())
        craft = Craft.objects.get(name="Iznik Tile")
        self.assertRedirects(response, craft.get_absolute_url())
        self.assertEqual(craft.author, self.owner)
        self.assertEqual(list(craft.materials.all()), [self.material])
        self.assertEqual(craft.photos.count(), 1)
        self.assertEqual(craft.photos.get().alt_text, "A blue and white tile")

    def test_photo_is_resized_and_stored_as_jpeg(self):
        photo = make_image("big.png", size=(3200, 1000), image_format="PNG")
        self.client.post(self.url, self.form_data(**{"photos-0-image": photo}))
        stored = Photo.objects.get()
        self.assertTrue(stored.image.name.endswith(".jpg"))
        with stored.image.open("rb") as file, Image.open(file) as image:
            self.assertEqual(image.format, "JPEG")
            self.assertEqual(image.size, (1600, 500))

    def test_small_photo_is_not_enlarged(self):
        self.client.post(self.url, self.form_data())
        with Photo.objects.get().image.open("rb") as file, Image.open(file) as image:
            self.assertEqual(image.size, (120, 80))

    def test_missing_required_fields_keep_what_was_entered(self):
        response = self.client.post(self.url, self.form_data(name="", culture=""))
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertTrue(form.errors.get("name"))
        self.assertTrue(form.errors.get("culture"))
        self.assertContains(response, "A painted tile")
        self.assertContains(response, 'role="alert"')
        self.assertFalse(Craft.objects.filter(description="A painted tile").exists())

    def test_location_is_required(self):
        response = self.client.post(self.url, self.form_data(latitude="", longitude=""))
        self.assertContains(response, "Choose the location on the map.")
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_location_out_of_range_is_refused(self):
        response = self.client.post(self.url, self.form_data(latitude="95"))
        self.assertTrue(response.context["form"].errors.get("latitude"))
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_a_photo_is_required(self):
        data = self.form_data()
        del data["photos-0-image"]
        data["photos-0-alt_text"] = ""
        response = self.client.post(self.url, data)
        self.assertContains(response, "Add at least one photo.")
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_alt_text_is_required(self):
        response = self.client.post(self.url, self.form_data(**{"photos-0-alt_text": ""}))
        self.assertTrue(response.context["photos"].forms[0].errors.get("alt_text"))
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_gif_is_refused(self):
        gif = make_image("photo.gif", image_format="GIF")
        response = self.client.post(self.url, self.form_data(**{"photos-0-image": gif}))
        self.assertContains(response, "Only JPG and PNG photos are allowed.")
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_file_that_is_not_an_image_is_refused(self):
        text = SimpleUploadedFile("photo.jpg", b"not an image", content_type="image/jpeg")
        response = self.client.post(self.url, self.form_data(**{"photos-0-image": text}))
        self.assertTrue(response.context["photos"].forms[0].errors.get("image"))
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    @patch("craft1.forms.MAX_PHOTO_SIZE", 100)
    def test_photo_over_the_size_limit_is_refused(self):
        response = self.client.post(self.url, self.form_data())
        self.assertContains(response, "Photos can be at most 5 MB.")
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_region_only_needs_a_region_name(self):
        response = self.client.post(self.url, self.form_data(location_precision="region"))
        self.assertTrue(response.context["form"].errors.get("region_name"))
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_region_only_hides_the_exact_location(self):
        self.client.post(
            self.url, self.form_data(location_precision="region", region_name="Iznik, Bursa")
        )
        craft = Craft.objects.get(name="Iznik Tile")
        response = self.client.get(craft.get_absolute_url())
        self.assertContains(response, "Iznik, Bursa")
        self.assertNotContains(response, "40.4291")
        self.assertNotContains(response, "29.721")

    def test_year_made_in_the_future_is_refused(self):
        next_year = timezone.now().year + 1
        response = self.client.post(self.url, self.form_data(year_precision="exact", year_from=str(next_year)))
        self.assertTrue(response.context["form"].errors.get("year_from"))

    def test_pending_categories_are_not_offered(self):
        pending = Category.objects.create(name="Gourd carving", status=Category.Status.PENDING)
        response = self.client.get(self.url)
        self.assertNotIn(pending, response.context["form"].fields["category"].queryset)
        response = self.client.post(self.url, self.form_data(category=pending.pk))
        self.assertTrue(response.context["form"].errors.get("category"))


class EditCraftTests(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.photo = self.make_photo(self.craft)
        self.url = reverse("craft_edit", args=[self.craft.pk])
        self.client.force_login(self.owner)

    def test_form_is_filled_in(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="Kilim"')
        self.assertContains(response, 'value="37.871234"')
        self.assertContains(response, self.photo.image.url)

    def test_other_users_get_403(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        response = self.client.post(self.url, self.edit_data([self.photo], name="Changed"))
        self.assertEqual(response.status_code, 403)
        self.craft.refresh_from_db()
        self.assertEqual(self.craft.name, "Kilim")

    def test_staff_edit_in_the_admin_not_here(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_craft_of_a_deleted_user_gets_403(self):
        self.craft.author = None
        self.craft.save()
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_visitor_is_sent_to_log_in(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.url}')

    def test_changes_are_saved_and_the_author_stays(self):
        response = self.client.post(self.url, self.edit_data([self.photo], name="Konya Kilim"))
        self.assertRedirects(response, self.craft.get_absolute_url())
        self.craft.refresh_from_db()
        self.assertEqual(self.craft.name, "Konya Kilim")
        self.assertEqual(self.craft.author, self.owner)

    def test_alt_text_can_be_changed(self):
        self.client.post(self.url, self.edit_data([self.photo], **{"photos-0-alt_text": "A red rug"}))
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.alt_text, "A red rug")

    def test_the_last_photo_cant_be_removed(self):
        response = self.client.post(self.url, self.edit_data([self.photo], **{"photos-0-DELETE": "on"}))
        self.assertContains(response, "Add at least one photo.")
        self.assertTrue(Photo.objects.filter(pk=self.photo.pk).exists())

    def test_removing_a_photo_deletes_its_file(self):
        second = self.make_photo(self.craft, alt_text="The back")
        name = second.image.name
        self.client.post(self.url, self.edit_data([self.photo, second], **{"photos-1-DELETE": "on"}))
        self.assertFalse(Photo.objects.filter(pk=second.pk).exists())
        self.assertFalse(default_storage.exists(name))
        self.assertTrue(Photo.objects.filter(pk=self.photo.pk).exists())

    def test_a_photo_can_be_added(self):
        data = self.edit_data([self.photo])
        data.update({
            "photos-TOTAL_FORMS": "2",
            "photos-1-image": make_image("new.png", image_format="PNG"),
            "photos-1-alt_text": "Detail of the pattern",
        })
        self.client.post(self.url, data)
        self.assertEqual(self.craft.photos.count(), 2)
        self.assertEqual(self.craft.photos.last().alt_text, "Detail of the pattern")

    def test_owner_sees_edit_and_delete_links(self):
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, f'href="{self.url}"')
        self.assertContains(response, f'href="{reverse("craft_delete", args=[self.craft.pk])}"')


class DeleteCraftTests(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.photo = self.make_photo(self.craft)
        self.url = reverse("craft_delete", args=[self.craft.pk])
        self.client.force_login(self.owner)

    def test_get_asks_and_deletes_nothing(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Delete craft")
        self.assertTrue(Craft.objects.filter(pk=self.craft.pk).exists())

    def test_post_deletes_the_craft_and_its_photo_files(self):
        name = self.photo.image.name
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("home"))
        self.assertContains(response, "has been deleted")
        self.assertFalse(Craft.objects.filter(pk=self.craft.pk).exists())
        self.assertFalse(default_storage.exists(name))

    def test_other_users_get_403(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.assertTrue(Craft.objects.filter(pk=self.craft.pk).exists())

    def test_hidden_craft_of_another_user_is_not_found(self):
        self.craft.is_hidden = True
        self.craft.save()
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url).status_code, 404)
