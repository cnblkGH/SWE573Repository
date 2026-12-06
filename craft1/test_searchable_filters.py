from django.contrib.staticfiles import finders
from django.urls import reverse

from .tests import CraftTestBase

LIBRARY = "tom-select@2.6.2/dist/js/tom-select.complete.min.js"
THEME = "tom-select@2.6.2/dist/css/tom-select.bootstrap5.min.css"


class SearchableFilterTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()

    def test_the_four_filter_lists_are_searchable(self):
        response = self.client.get(reverse("craft_list"))
        self.assertContains(response, 'data-searchable="true"', count=4)
        for name in ["country", "category", "material", "color"]:
            self.assertContains(response, f'name="{name}"')
        self.assertNotContains(response, 'name="q" data-searchable')

    def test_library_and_theme_load_with_integrity_hashes(self):
        for url in [reverse("home"), reverse("craft_list")]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, LIBRARY)
                self.assertContains(response, THEME)
                self.assertContains(response, 'integrity="sha384-', count=4)
                self.assertContains(response, "craft1/searchable-select.js")

    def test_not_loaded_where_there_are_no_filters(self):
        response = self.client.get(self.craft.get_absolute_url())
        self.assertNotContains(response, LIBRARY)

    def test_the_setup_script_exists(self):
        self.assertIsNotNone(finders.find("craft1/searchable-select.js"))

    def test_the_filters_still_send_the_same_parameters(self):
        response = self.client.get(reverse("craft_list"), {"country": "TR", "category": self.category.pk})
        self.assertEqual([craft.name for craft in response.context["page_obj"].object_list], ["Kilim"])
        self.assertContains(response, '<option value="TR" selected>', html=False)
