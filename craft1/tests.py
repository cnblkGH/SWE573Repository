from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import Category, Color, Craft, CraftPart, CraftStory, Material, Photo, Source


class CraftTestBase(TestCase):
    def setUp(self):
        self.category = Category.objects.get(name="Textiles")
        self.owner = User.objects.create_user("ayse", password="test-pass-123")
        self.other = User.objects.create_user("mehmet", password="test-pass-123")
        self.staff = User.objects.create_user(
            "admin", password="test-pass-123", is_staff=True
        )

    def make_craft(self, **extra):
        data = {
            "name": "Kilim",
            "description": "A flat woven rug",
            "how_made": "Woven on a loom",
            "culture": "Central Anatolia",
            "category": self.category,
            "country": "TR",
            "author": self.owner,
            "latitude": Decimal("37.871234"),
            "longitude": Decimal("32.484567"),
        }
        data.update(extra)
        return Craft.objects.create(**data)


class PublicLocationTests(CraftTestBase):
    def test_exact_location_is_returned_as_stored(self):
        craft = self.make_craft()
        location = craft.public_location()
        self.assertEqual(location["latitude"], 37.871234)
        self.assertEqual(location["longitude"], 32.484567)
        self.assertEqual(location["precision"], "exact")

    def test_region_only_is_rounded(self):
        craft = self.make_craft(location_precision="region", region_name="Konya")
        location = craft.public_location()
        self.assertEqual(location["latitude"], 37.9)
        self.assertEqual(location["longitude"], 32.5)
        self.assertEqual(location["region_name"], "Konya")

    def test_region_only_never_contains_exact_point(self):
        craft = self.make_craft(location_precision="region", region_name="Konya")
        location = craft.public_location()
        self.assertNotEqual(location["latitude"], float(craft.latitude))
        self.assertNotEqual(location["longitude"], float(craft.longitude))

    def test_region_only_with_negative_coordinates(self):
        craft = self.make_craft(
            country="MX",
            latitude=Decimal("17.073456"),
            longitude=Decimal("-96.726589"),
            location_precision="region",
            region_name="Oaxaca",
        )
        location = craft.public_location()
        self.assertEqual(location["latitude"], 17.1)
        self.assertEqual(location["longitude"], -96.7)


class VisibleToTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.visible = self.make_craft(name="Visible")
        self.hidden = self.make_craft(
            name="Hidden", is_hidden=True, hidden_reason="Wrong info"
        )

    def visible_names(self, user):
        return set(Craft.objects.visible_to(user).values_list("name", flat=True))

    def test_anonymous_user_does_not_see_hidden_crafts(self):
        self.assertEqual(self.visible_names(None), {"Visible"})

    def test_other_user_does_not_see_hidden_crafts(self):
        self.assertEqual(self.visible_names(self.other), {"Visible"})

    def test_owner_sees_own_hidden_craft(self):
        self.assertEqual(self.visible_names(self.owner), {"Visible", "Hidden"})

    def test_staff_sees_hidden_crafts(self):
        self.assertEqual(self.visible_names(self.staff), {"Visible", "Hidden"})


class DeletedUserTests(CraftTestBase):
    def test_crafts_are_kept_when_author_is_deleted(self):
        craft = self.make_craft()
        self.owner.delete()
        craft.refresh_from_db()
        self.assertIsNone(craft.author)


class UniqueNameTests(TestCase):
    def test_material_names_are_unique_ignoring_case(self):
        Material.objects.create(name="Wool")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Material.objects.create(name="wool")

    def test_material_keeps_its_case(self):
        material = Material.objects.create(name="  Silk ")
        self.assertEqual(material.name, "Silk")

    def test_category_names_are_unique_ignoring_case(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Category.objects.create(name="textiles")


class SourceTests(CraftTestBase):
    def test_source_needs_url_or_description(self):
        craft = self.make_craft()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Source.objects.create(craft=craft)

    def test_source_with_only_description_is_fine(self):
        craft = self.make_craft()
        Source.objects.create(craft=craft, description="Anatolian Kilims, 1998")
        self.assertEqual(craft.sources.count(), 1)


class AttributeValidationTests(CraftTestBase):
    def assert_attributes_invalid(self, attributes):
        craft = self.make_craft()
        craft.attributes = attributes
        with self.assertRaises(ValidationError) as context:
            craft.full_clean()
        self.assertIn("attributes", context.exception.message_dict)

    def test_flat_text_attributes_are_valid(self):
        craft = self.make_craft()
        craft.attributes = {"Knots per cm²": "36", "Firing": "wood kiln"}
        craft.full_clean()

    def test_empty_attributes_are_valid(self):
        self.make_craft(attributes={}).full_clean()

    def test_list_is_rejected(self):
        self.assert_attributes_invalid(["Length", "2 m"])

    def test_number_value_is_rejected(self):
        self.assert_attributes_invalid({"Knots per cm²": 36})

    def test_nested_object_is_rejected(self):
        self.assert_attributes_invalid({"Size": {"width": "1 m"}})

    def test_empty_name_or_value_is_rejected(self):
        self.assert_attributes_invalid({" ": "2 m"})
        self.assert_attributes_invalid({"Length": " "})

    def test_too_long_name_or_value_is_rejected(self):
        self.assert_attributes_invalid({"x" * 51: "2 m"})
        self.assert_attributes_invalid({"Length": "x" * 201})

    def test_too_many_attributes_are_rejected(self):
        self.assert_attributes_invalid({f"Name {i}": "value" for i in range(21)})


class CraftPartTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.steel = Material.objects.create(name="Steel")
        self.walnut = Material.objects.create(name="Walnut")
        self.brass = Material.objects.create(name="Brass")
        self.wool = Material.objects.create(name="Wool")

    def test_part_names_are_unique_per_craft_ignoring_case(self):
        knife = self.make_craft(name="Knife")
        CraftPart.objects.create(craft=knife, name="Handle")
        with self.assertRaises(IntegrityError), transaction.atomic():
            CraftPart.objects.create(craft=knife, name="handle")

    def test_same_part_name_on_different_crafts_is_fine(self):
        first = self.make_craft(name="Knife")
        second = self.make_craft(name="Axe")
        CraftPart.objects.create(craft=first, name="Handle")
        CraftPart.objects.create(craft=second, name="Handle")
        self.assertEqual(CraftPart.objects.filter(name="Handle").count(), 2)

    def test_with_material_finds_material_only_in_a_part(self):
        knife = self.make_craft(name="Knife")
        knife.materials.add(self.steel)
        handle = CraftPart.objects.create(craft=knife, name="Handle")
        handle.materials.add(self.walnut)
        self.assertEqual(list(Craft.objects.with_material(self.walnut)), [knife])

    def test_with_material_returns_each_craft_once(self):
        knife = self.make_craft(name="Knife")
        knife.materials.add(self.brass)
        for name in ["Handle", "Guard"]:
            part = CraftPart.objects.create(craft=knife, name=name)
            part.materials.add(self.brass)
        self.assertEqual(list(Craft.objects.with_material(self.brass)), [knife])

    def test_with_material_ignores_crafts_without_it(self):
        kilim = self.make_craft(name="Kilim")
        kilim.materials.add(self.wool)
        self.assertEqual(list(Craft.objects.with_material(self.steel)), [])


class ColorTests(CraftTestBase):
    def test_starter_colours_exist_in_order(self):
        names = list(Color.objects.values_list("name", flat=True))
        self.assertEqual(len(names), 14)
        self.assertEqual(names[0], "Red")
        self.assertEqual(names[-1], "Multicolour")

    def test_colour_names_are_unique_ignoring_case(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Color.objects.create(name="red", hex="#ff0000")

    def test_bad_hex_is_rejected_by_the_database(self):
        for bad in ["red", "#12345", "#GGGGGG", "#FF0000"]:
            with self.subTest(hex=bad):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Color.objects.create(name=f"Test {bad}", hex=bad)

    def test_bad_hex_gives_a_form_error(self):
        color = Color(name="Teal", hex="teal")
        with self.assertRaises(ValidationError) as context:
            color.full_clean()
        self.assertIn("hex", context.exception.message_dict)

    def test_craft_can_have_no_colours(self):
        craft = self.make_craft()
        craft.full_clean()
        self.assertEqual(craft.colors.count(), 0)

    def test_filter_by_colour_returns_each_craft_once(self):
        red = Color.objects.get(name="Red")
        blue = Color.objects.get(name="Blue")
        kilim = self.make_craft(name="Kilim")
        kilim.colors.add(red, blue)
        plate = self.make_craft(name="Plate")
        plate.colors.add(blue)
        self.assertEqual(list(Craft.objects.filter(colors=red)), [kilim])
        self.assertEqual(
            set(Craft.objects.filter(colors=blue).values_list("name", flat=True)),
            {"Kilim", "Plate"},
        )

    def test_deleting_a_craft_keeps_its_colours(self):
        craft = self.make_craft()
        craft.colors.add(Color.objects.get(name="Red"))
        craft.delete()
        self.assertTrue(Color.objects.filter(name="Red").exists())


class CraftStoryTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()

    def write(self, author, **extra):
        return CraftStory.objects.create(
            craft=self.craft, author=author, text="A story", **extra
        )

    def test_one_story_per_user_per_craft(self):
        self.write(self.other)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.write(self.other)

    def test_different_users_can_write_about_the_same_craft(self):
        self.write(self.owner)
        self.write(self.other)
        self.assertEqual(self.craft.stories.count(), 2)

    def test_hidden_story_is_only_visible_to_its_author_and_staff(self):
        self.write(self.owner, is_hidden=True, hidden_reason="Off topic")
        self.assertEqual(CraftStory.objects.visible_to(None).count(), 0)
        self.assertEqual(CraftStory.objects.visible_to(self.other).count(), 0)
        self.assertEqual(CraftStory.objects.visible_to(self.owner).count(), 1)
        self.assertEqual(CraftStory.objects.visible_to(self.staff).count(), 1)

    def test_deleting_the_author_deletes_their_stories(self):
        self.write(self.other)
        self.other.delete()
        self.assertEqual(CraftStory.objects.count(), 0)

    def test_too_long_story_gives_a_form_error(self):
        story = CraftStory(
            craft=self.craft, author=self.other, text="x" * (CraftStory.MAX_LENGTH + 1)
        )
        with self.assertRaises(ValidationError) as context:
            story.full_clean()
        self.assertIn("text", context.exception.message_dict)


class HomePageTests(TestCase):
    def setUp(self):
        self.response = self.client.get(reverse("home"))

    def test_home_page_uses_the_base_template(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertTemplateUsed(self.response, "base.html")
        self.assertTemplateUsed(self.response, "craft1/home.html")

    def test_base_template_accessibility_basics(self):
        self.assertContains(self.response, '<html lang="en">')
        self.assertContains(self.response, 'name="viewport"')
        self.assertContains(self.response, 'href="#content"')
        self.assertContains(self.response, '<main id="content"')
        self.assertContains(self.response, '<label for="site-search"')

    def test_bootstrap_is_loaded_with_integrity_hashes(self):
        self.assertContains(self.response, "bootstrap@5.3.9/dist/css/bootstrap.min.css")
        self.assertContains(self.response, "bootstrap@5.3.9/dist/js/bootstrap.bundle.min.js")
        self.assertContains(self.response, 'integrity="sha384-yEPZ7jP9S0QKiUQ0m3jjsO4ProIW7wvR9gXkI7JOGa2XVsw53Yke2bsdkBbjmmiX"')
        self.assertContains(self.response, 'integrity="sha384-WyOxWvTyr1QaMPfiPJSv76iReVthorl5uWlFtZPyK0IEB0hGzo9y5Bp9mYanr8Bu"')

    def test_search_text_is_escaped(self):
        response = self.client.get(reverse("home"), {"q": '"><script>alert(1)</script>'})
        self.assertNotContains(response, "<script>alert(1)</script>")


class CraftPageTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.wool = Material.objects.create(name="Wool")
        self.craft = self.make_craft(
            name="Konya Kilim",
            maker_name="Fatma Y.",
            attributes={"Knots per cm²": "36"},
        )
        self.craft.materials.add(self.wool)
        self.craft.colors.add(Color.objects.get(name="Red"))
        Photo.objects.create(craft=self.craft, image="crafts/test/kilim.jpg", alt_text="A red kilim")
        Source.objects.create(craft=self.craft, url="https://example.org/kilim", description="About kilims")
        self.url = self.craft.get_absolute_url()

    def test_visible_craft_shows_its_details(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "craft1/craft_detail.html")
        for text in ["Konya Kilim", "Fatma Y.", "Wool", "Red", "Knots per cm²", "36",
                     "A red kilim", "About kilims"]:
            self.assertContains(response, text)

    def test_url(self):
        self.assertEqual(self.url, f"/crafts/{self.craft.pk}/")

    def test_missing_craft_is_404(self):
        response = self.client.get(reverse("craft_detail", args=[999999]))
        self.assertEqual(response.status_code, 404)

    def test_hidden_craft_is_404_for_visitors_and_other_users(self):
        self.craft.is_hidden = True
        self.craft.save()
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_hidden_craft_shows_banner_to_owner_and_staff(self):
        self.craft.is_hidden = True
        self.craft.hidden_reason = "Wrong country"
        self.craft.save()
        for user in [self.owner, self.staff]:
            self.client.force_login(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Hidden by admin")
            self.assertContains(response, "Wrong country")

    def test_region_only_never_shows_the_exact_point(self):
        self.craft.location_precision = "region"
        self.craft.region_name = "Konya"
        self.craft.save()
        response = self.client.get(self.url)
        self.assertContains(response, "Konya")
        for exact in ["37.871234", "32.484567", "37.87", "32.48"]:
            self.assertNotContains(response, exact)

    def test_deleted_author_shows_deleted_user(self):
        self.owner.delete()
        response = self.client.get(self.url)
        self.assertContains(response, "deleted user")

    def test_owner_sees_edit_and_others_see_report(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.url), ">Edit<")
        self.client.force_login(self.other)
        response = self.client.get(self.url)
        self.assertContains(response, ">Report<")
        self.assertNotContains(response, ">Edit<")

    def count_queries(self, url):
        with CaptureQueriesContext(connection) as context:
            self.client.get(url)
        return len(context.captured_queries)

    def add_part_photo_and_story(self, i):
        part = CraftPart.objects.create(craft=self.craft, name=f"Part {i}")
        part.materials.add(self.wool)
        Photo.objects.create(craft=self.craft, image=f"crafts/test/{i}.jpg", alt_text="x")
        CraftStory.objects.create(
            craft=self.craft,
            author=User.objects.create_user(f"writer{i}", password="test-pass-123"),
            text="A story",
        )

    def test_query_count_does_not_grow_with_more_content(self):
        self.add_part_photo_and_story(0)
        small = self.count_queries(self.url)
        for i in range(1, 4):
            self.add_part_photo_and_story(i)
        self.assertEqual(self.count_queries(self.url), small)


class CraftPageStoryTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.url = self.craft.get_absolute_url()
        CraftStory.objects.create(craft=self.craft, author=self.owner, text="A visible story")
        CraftStory.objects.create(
            craft=self.craft,
            author=self.other,
            text="A hidden story",
            is_hidden=True,
            hidden_reason="Off topic",
        )

    def test_visitor_sees_only_visible_stories(self):
        response = self.client.get(self.url)
        self.assertContains(response, "A visible story")
        self.assertNotContains(response, "A hidden story")

    def test_other_user_does_not_see_hidden_story(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.url)
        self.assertNotContains(response, "A hidden story")

    def test_author_sees_own_hidden_story_with_note(self):
        self.client.force_login(self.other)
        response = self.client.get(self.url)
        self.assertContains(response, "A hidden story")
        self.assertContains(response, "Off topic")

    def test_staff_see_hidden_story(self):
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(self.url), "A hidden story")


class MapDataTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.url = reverse("craft_map_data")
        self.craft = self.make_craft(name="Konya Kilim")
        Photo.objects.create(craft=self.craft, image="crafts/test/kilim.jpg", alt_text="A red kilim")

    def crafts_in(self, response):
        return {craft["id"]: craft for craft in response.json()["crafts"]}

    def test_returns_json_with_only_the_needed_fields(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        craft = self.crafts_in(response)[self.craft.pk]
        self.assertEqual(
            set(craft),
            {"id", "name", "url", "category", "country", "photo", "photo_alt", "location"},
        )
        self.assertEqual(craft["name"], "Konya Kilim")
        self.assertEqual(craft["url"], self.craft.get_absolute_url())
        self.assertEqual(craft["country"], "Türkiye")
        self.assertEqual(craft["photo_alt"], "A red kilim")
        self.assertTrue(craft["photo"].endswith("crafts/test/kilim.jpg"))

    def test_craft_without_photo(self):
        bare = self.make_craft(name="No photo yet")
        craft = self.crafts_in(self.client.get(self.url))[bare.pk]
        self.assertIsNone(craft["photo"])

    def test_hidden_craft_only_for_its_owner(self):
        self.craft.is_hidden = True
        self.craft.save()
        self.assertNotIn(self.craft.pk, self.crafts_in(self.client.get(self.url)))
        self.client.force_login(self.other)
        self.assertNotIn(self.craft.pk, self.crafts_in(self.client.get(self.url)))
        self.client.force_login(self.owner)
        self.assertIn(self.craft.pk, self.crafts_in(self.client.get(self.url)))

    def test_region_only_is_rounded_and_never_exact(self):
        self.craft.location_precision = "region"
        self.craft.region_name = "Konya"
        self.craft.save()
        response = self.client.get(self.url)
        location = self.crafts_in(response)[self.craft.pk]["location"]
        self.assertEqual(location["latitude"], 37.9)
        self.assertEqual(location["longitude"], 32.5)
        self.assertEqual(location["region_name"], "Konya")
        for exact in [b"37.871234", b"32.484567", b"37.87", b"32.48"]:
            self.assertNotIn(exact, response.content)

    def test_empty_list_when_there_are_no_crafts(self):
        Craft.objects.all().delete()
        self.assertEqual(self.client.get(self.url).json(), {"crafts": []})

    def count_queries(self):
        with CaptureQueriesContext(connection) as context:
            self.client.get(self.url)
        return len(context.captured_queries)

    def test_query_count_does_not_grow_with_more_crafts(self):
        self.make_craft(name="Second")
        small = self.count_queries()
        for i in range(8):
            craft = self.make_craft(name=f"Craft {i}")
            Photo.objects.create(craft=craft, image=f"crafts/test/{i}.jpg", alt_text="x")
        self.assertEqual(self.count_queries(), small)

    def test_home_page_loads_the_map_data_and_clustering(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'data-url="{self.url}"')
        self.assertContains(response, "leaflet.markercluster@1.5.3")


class SearchAndFilterTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        ceramics = Category.objects.get(name="Ceramics")
        metalwork = Category.objects.get(name="Metalwork")
        self.other_category = Category.objects.get(name="Other")
        self.pending = Category.objects.create(name="Reed weaving", suggested_by=self.owner)
        self.wool = Material.objects.create(name="Wool")
        self.clay = Material.objects.create(name="Clay")
        self.steel = Material.objects.create(name="Steel")
        self.walnut = Material.objects.create(name="Walnut")
        self.reed = Material.objects.create(name="Reed")
        self.red = Color.objects.get(name="Red")
        self.blue = Color.objects.get(name="Blue")

        self.kilim = self.make_craft(name="Anatolian Kilim")
        self.kilim.materials.add(self.wool)
        self.kilim.colors.add(self.red)

        self.plate = self.make_craft(name="Iznik Plate", category=ceramics)
        self.plate.materials.add(self.clay)
        self.plate.colors.add(self.blue)

        self.knife = self.make_craft(name="Taxco Knife", category=metalwork, country="MX")
        self.knife.materials.add(self.steel)
        for part_name in ["Handle", "Guard"]:
            part = CraftPart.objects.create(craft=self.knife, name=part_name)
            part.materials.add(self.walnut)

        self.basket = self.make_craft(name="Reed Basket", category=self.pending, country="JP")
        self.basket.materials.add(self.reed)

    def list_names(self, params=None):
        response = self.client.get(reverse("craft_list"), params or {})
        self.assertEqual(response.status_code, 200)
        return [craft.name for craft in response.context["page_obj"].object_list]

    def map_names(self, params=None):
        response = self.client.get(reverse("craft_map_data"), params or {})
        return [craft["name"] for craft in response.json()["crafts"]]

    def assert_both(self, params, expected):
        self.assertCountEqual(self.list_names(params), expected)
        self.assertCountEqual(self.map_names(params), expected)

    def test_no_filters_shows_everything(self):
        self.assert_both({}, ["Anatolian Kilim", "Iznik Plate", "Taxco Knife", "Reed Basket"])

    def test_search_matches_part_of_the_name_in_any_case(self):
        self.assert_both({"q": "kilim"}, ["Anatolian Kilim"])
        self.assert_both({"q": "NATOLIAN KIL"}, ["Anatolian Kilim"])

    def test_country_filter(self):
        self.assert_both({"country": "MX"}, ["Taxco Knife"])

    def test_category_filter(self):
        ceramics = Category.objects.get(name="Ceramics")
        self.assert_both({"category": ceramics.pk}, ["Iznik Plate"])

    def test_other_includes_pending_categories(self):
        self.assert_both({"category": self.other_category.pk}, ["Reed Basket"])

    def test_pending_categories_are_not_offered(self):
        response = self.client.get(reverse("craft_list"))
        offered = list(response.context["form"].fields["category"].queryset)
        self.assertIn(self.other_category, offered)
        self.assertNotIn(self.pending, offered)

    def test_material_filter_finds_parts_and_lists_once(self):
        self.assert_both({"material": self.walnut.pk}, ["Taxco Knife"])

    def test_colour_filter(self):
        self.assert_both({"color": self.red.pk}, ["Anatolian Kilim"])

    def test_filters_combine(self):
        ceramics = Category.objects.get(name="Ceramics")
        self.assert_both({"country": "TR", "category": ceramics.pk}, ["Iznik Plate"])
        self.assert_both({"country": "TR", "color": self.red.pk}, ["Anatolian Kilim"])

    def test_only_useful_choices_are_offered(self):
        form = self.client.get(reverse("craft_list")).context["form"]
        countries = [code for code, _ in form.fields["country"].choices if code]
        self.assertCountEqual(countries, ["TR", "MX", "JP"])
        self.assertCountEqual(form.fields["color"].queryset, [self.red, self.blue])
        self.assertIn(self.walnut, form.fields["material"].queryset)

    def test_hidden_crafts_only_for_their_owner(self):
        self.kilim.is_hidden = True
        self.kilim.save()
        self.assertNotIn("Anatolian Kilim", self.list_names({"q": "kilim"}))
        self.assertNotIn("Anatolian Kilim", self.map_names({"q": "kilim"}))
        self.client.force_login(self.owner)
        self.assertIn("Anatolian Kilim", self.list_names({"q": "kilim"}))

    def test_invalid_values_are_ignored(self):
        for params in [{"category": "abc"}, {"country": "XX"}, {"material": "999999"}, {"page": "abc"}]:
            with self.subTest(params=params):
                self.assertEqual(len(self.list_names(params)), 4)
                self.assertEqual(len(self.map_names(params)), 4)

    def test_empty_result_offers_to_clear_filters(self):
        response = self.client.get(reverse("craft_list"), {"q": "nothing like this"})
        self.assertContains(response, "No crafts found")
        self.assertContains(response, "Clear the filters")

    def test_accessibility_of_the_list(self):
        for i in range(12):
            self.make_craft(name=f"Extra {i}")
        response = self.client.get(reverse("craft_list"))
        self.assertContains(response, 'role="status"')
        self.assertContains(response, 'aria-label="Pages"')
        self.assertContains(response, 'aria-current="page"')
        self.assertContains(response, '<label for="id_country"')

    def test_header_search_goes_to_the_list(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'action="{reverse("craft_list")}"')


class PaginationTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        for i in range(14):
            self.make_craft(name=f"Kilim {i}")
        self.make_craft(name="Plate")

    def test_twelve_per_page_and_filters_kept(self):
        response = self.client.get(reverse("craft_list"), {"q": "kilim"})
        page_obj = response.context["page_obj"]
        self.assertEqual(len(page_obj.object_list), 12)
        self.assertEqual(page_obj.paginator.count, 14)
        self.assertContains(response, "q=kilim&page=2")
        page_two = self.client.get(reverse("craft_list"), {"q": "kilim", "page": 2})
        self.assertEqual(len(page_two.context["page_obj"].object_list), 2)

    def test_page_too_high_shows_the_last_page(self):
        response = self.client.get(reverse("craft_list"), {"page": 99})
        self.assertEqual(response.context["page_obj"].number, 2)

    def count_queries(self):
        with CaptureQueriesContext(connection) as context:
            self.client.get(reverse("craft_list"))
        return len(context.captured_queries)

    def test_query_count_does_not_grow_with_more_results(self):
        Craft.objects.exclude(name="Plate").delete()
        Photo.objects.create(craft=Craft.objects.get(name="Plate"), image="crafts/test/p.jpg", alt_text="x")
        small = self.count_queries()
        for i in range(10):
            craft = self.make_craft(name=f"More {i}")
            Photo.objects.create(craft=craft, image=f"crafts/test/m{i}.jpg", alt_text="x")
        self.assertEqual(self.count_queries(), small)
