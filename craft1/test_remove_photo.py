from django.urls import reverse

from .test_craft_form import CraftFormTestBase

REMOVE_BUTTON = '<button type="button" class="btn btn-sm btn-outline-secondary remove-photo" hidden>Remove photo</button>'


class RemovePhotoTests(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def test_every_new_photo_row_has_the_button(self):
        response = self.client.get(reverse("craft_add"))
        self.assertContains(response, REMOVE_BUTTON, count=3)

    def test_saved_photo_has_the_checkbox_not_the_button(self):
        craft = self.make_craft()
        self.make_photo(craft)
        response = self.client.get(reverse("craft_edit", args=[craft.pk]))
        self.assertContains(response, "Remove this photo")
        self.assertContains(response, REMOVE_BUTTON, count=3)
        self.assertEqual(response.content.decode().count('class="photo-row'), 4)

    def test_cleared_rows_are_skipped(self):
        response = self.client.post(reverse("craft_add"), self.form_data(**{
            "photos-1-alt_text": "",
            "photos-1-caption": "",
            "photos-2-alt_text": "",
            "photos-2-caption": "",
        }))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.owner.crafts.get(name="Iznik Tile").photos.count(), 1)
