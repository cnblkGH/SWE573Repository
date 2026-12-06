from django.db import IntegrityError, transaction
from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from . import sample
from .dates import describe, ordinal
from .models import Craft
from .test_craft_form import CraftFormTestBase
from .test_sample_data import SampleDataTestBase, test_data


class DescribeTests(SimpleTestCase):
    def test_ordinals(self):
        expected = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 11: "11th", 12: "12th", 13: "13th", 19: "19th", 21: "21st", 22: "22nd"}
        for number, text in expected.items():
            with self.subTest(number=number):
                self.assertEqual(ordinal(number), text)

    def test_each_precision(self):
        self.assertEqual(describe("exact", 1989, None), "1989")
        self.assertEqual(describe("around", 1950, None), "c. 1950")
        self.assertEqual(describe("between", 1920, 1940), "1920\u20131940")
        self.assertEqual(describe("century", 1801, 1900), "19th century")
        self.assertEqual(describe("unknown", None, None), "Date unknown")
        self.assertEqual(describe("", None, None), "")


class YearFormTests(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def add(self, **fields):
        return self.client.post(reverse("craft_add"), self.form_data(**fields))

    def saved(self):
        return Craft.objects.get(name="Iznik Tile")

    def test_each_precision_is_saved_and_shown(self):
        cases = [
            ({"year_precision": "exact", "year_from": "1989"}, (1989, None), "1989"),
            ({"year_precision": "around", "year_from": "1950", "year_to": "1960"}, (1950, None), "c. 1950"),
            ({"year_precision": "between", "year_from": "1920", "year_to": "1940"}, (1920, 1940), "1920\u20131940"),
            ({"year_precision": "century", "century": "19", "year_from": "5"}, (1801, 1900), "19th century"),
            ({"year_precision": "unknown", "year_from": "1900"}, (None, None), "Date unknown"),
        ]
        for fields, years, shown in cases:
            with self.subTest(precision=fields["year_precision"]):
                Craft.objects.filter(name="Iznik Tile").delete()
                response = self.add(**fields)
                craft = self.saved()
                self.assertRedirects(response, craft.get_absolute_url())
                self.assertEqual((craft.year_from, craft.year_to), years)
                self.assertContains(self.client.get(craft.get_absolute_url()), shown)

    def test_not_given_shows_nothing(self):
        self.add()
        self.assertNotContains(self.client.get(self.saved().get_absolute_url()), "Date made")

    def test_invalid_years_are_refused(self):
        next_year = timezone.now().year + 1
        cases = [
            ({"year_precision": "exact"}, "year_from", "Enter the year."),
            ({"year_precision": "between", "year_from": "1940", "year_to": "1920"}, "year_to", "The second year has to be after the first."),
            ({"year_precision": "between", "year_from": "1940"}, "year_to", "Enter the second year."),
            ({"year_precision": "between", "year_from": "2000", "year_to": str(next_year)}, "year_to", "The date made can't be in the future."),
            ({"year_precision": "century"}, "century", "Give the century."),
            ({"year_precision": "century", "century": "22"}, "century", "The date made can't be in the future."),
        ]
        for fields, field, message in cases:
            with self.subTest(fields=fields):
                response = self.add(**fields)
                self.assertEqual(response.status_code, 200)
                self.assertIn(message, response.context["form"].errors.get(field, []))
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_editing_a_century_shows_the_century(self):
        craft = self.make_craft(year_precision="century", year_from=1801, year_to=1900)
        self.make_photo(craft)
        response = self.client.get(reverse("craft_edit", args=[craft.pk]))
        self.assertEqual(response.context["form"].initial.get("century"), 19)

    def test_the_form_has_the_year_fields(self):
        response = self.client.get(reverse("craft_add"))
        for name in ["year_precision", "year_from", "year_to", "century"]:
            self.assertContains(response, f'name="{name}"')
        self.assertContains(response, 'data-year-for="between"')


class YearModelTests(CraftFormTestBase):
    def test_the_database_refuses_a_range_backwards(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_craft(year_precision="between", year_from=1940, year_to=1920)

    def test_years_are_searchable(self):
        self.make_craft(name="Old rug", year_precision="century", year_from=1801, year_to=1900)
        response = self.client.get(reverse("craft_list"), {"q": "19th century"})
        self.assertEqual([craft.name for craft in response.context["page_obj"].object_list], ["Old rug"])


class SampleYearTests(SampleDataTestBase):
    def test_loaded_updated_and_checked(self):
        data = test_data()
        data["crafts"][2].update(year_precision="exact", year_from=1989)
        self.write(data)
        self.run_command()
        self.assertEqual(Craft.objects.get(name="Test carving").date_made, "1989")
        data["crafts"][2].update(year_precision="around", year_from=1985)
        self.write(data)
        self.assertIn("Updated 1 craft.", self.run_command("--update"))
        self.assertEqual(Craft.objects.get(name="Test carving").date_made, "c. 1985")
        data["crafts"][2].update(year_precision="sometime")
        data["crafts"][1].update(year_precision="between", year_from=1990, year_to=1980)
        problems = sample.validate(data, self.folder / "photos")
        self.assertIn('Craft 3 ("Test carving"): "year_precision" "sometime" is unknown.', problems)
        self.assertIn('Craft 2 ("Test knife"): The second year has to be after the first.', problems)
