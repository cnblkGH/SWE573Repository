from decimal import Decimal
from importlib import import_module

from django.apps import apps
from django.urls import reverse

from .models import Craft, Material
from .tests import CraftTestBase

fill = import_module("craft1.migrations.0021_craft_public_location")
MEXICO = "14.5,-118.4,32.7,-86.7"


class MapAreaTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.wool = Material.objects.create(name="Wool")
        self.clay = Material.objects.create(name="Clay")
        self.kilim = self.make_craft(name="Anatolian kilim")
        self.kilim.materials.set([self.wool])
        self.alebrije = self.make_craft(
            name="Alebrije", country="MX", latitude=Decimal("17.073456"), longitude=Decimal("-96.726589"),
        )
        self.alebrije.materials.set([self.clay])
        self.rug = self.make_craft(
            name="Zapotec rug", country="MX", latitude=Decimal("17.0"), longitude=Decimal("-96.5"),
        )
        self.rug.materials.set([self.wool])

    def list_names(self, **params):
        response = self.client.get(reverse("craft_list"), params)
        return sorted(craft.name for craft in response.context["page_obj"].object_list)

    def map_names(self, **params):
        response = self.client.get(reverse("craft_map_data"), params)
        return sorted(craft["name"] for craft in response.json()["crafts"])


class PublicLocationFieldTests(MapAreaTestBase):
    def test_exact_crafts_keep_their_point(self):
        self.assertEqual((self.kilim.public_latitude, self.kilim.public_longitude), (Decimal("37.871234"), Decimal("32.484567")))

    def test_region_crafts_store_the_rounded_point_and_follow_edits(self):
        self.alebrije.location_precision = "region"
        self.alebrije.region_name = "Oaxaca"
        self.alebrije.save()
        self.alebrije.refresh_from_db()
        self.assertEqual((self.alebrije.public_latitude, self.alebrije.public_longitude), (Decimal("17.1"), Decimal("-96.7")))
        self.alebrije.location_precision = "exact"
        self.alebrije.save(update_fields=["location_precision"])
        self.alebrije.refresh_from_db()
        self.assertEqual(self.alebrije.public_latitude, Decimal("17.073456"))

    def test_the_migration_fills_existing_crafts(self):
        Craft.objects.update(public_latitude=None, public_longitude=None)
        Craft.objects.filter(pk=self.rug.pk).update(location_precision="region", region_name="Oaxaca")
        fill.fill_public_location(apps, None)
        self.rug.refresh_from_db()
        self.assertEqual((self.rug.public_latitude, self.rug.public_longitude), (Decimal("17.0"), Decimal("-96.5")))
        self.kilim.refresh_from_db()
        self.assertEqual(self.kilim.public_latitude, Decimal("37.871234"))


class MapAreaFilterTests(MapAreaTestBase):
    def test_only_crafts_in_the_area_on_the_map_and_in_the_list(self):
        self.assertEqual(self.list_names(bbox=MEXICO), ["Alebrije", "Zapotec rug"])
        self.assertEqual(self.map_names(bbox=MEXICO), ["Alebrije", "Zapotec rug"])

    def test_the_exact_point_of_a_region_craft_is_never_used(self):
        self.alebrije.location_precision = "region"
        self.alebrije.region_name = "Oaxaca"
        self.alebrije.save()
        around_exact_point = "17.07,-96.73,17.08,-96.72"
        self.assertEqual(self.list_names(bbox=around_exact_point), [])
        self.assertEqual(self.map_names(bbox=around_exact_point), [])
        around_rounded_point = "17.09,-96.71,17.11,-96.69"
        self.assertEqual(self.list_names(bbox=around_rounded_point), ["Alebrije"])

    def test_combined_with_other_filters_the_map_and_list_agree(self):
        for params in [{"material": self.wool.pk}, {"q": "rug"}, {"country": "MX"}]:
            with self.subTest(params=params):
                list_names = self.list_names(bbox=MEXICO, **params)
                self.assertEqual(list_names, self.map_names(bbox=MEXICO, **params))
        self.assertEqual(self.list_names(bbox=MEXICO, material=self.wool.pk), ["Zapotec rug"])

    def test_an_area_across_the_date_line(self):
        pacific = self.make_craft(name="Fijian mat", country="FJ", latitude=Decimal("-17.7"), longitude=Decimal("178.0"))
        samoa = self.make_craft(name="Samoan siapo", country="WS", latitude=Decimal("-13.8"), longitude=Decimal("-171.8"))
        self.assertEqual(self.list_names(bbox="-25,170,-10,-165"), sorted([pacific.name, samoa.name]))

    def test_a_broken_area_is_ignored(self):
        for bbox in ["1,2,3", "a,b,c,d", "50,0,10,10", "0,0,10,200"]:
            with self.subTest(bbox=bbox):
                self.assertEqual(len(self.list_names(bbox=bbox)), 3)

    def test_the_list_keeps_the_area_and_can_drop_it(self):
        response = self.client.get(reverse("craft_list"), {"bbox": MEXICO, "material": self.wool.pk})
        self.assertContains(response, "Only crafts in the chosen map area.")
        self.assertContains(response, f'href="{reverse("home")}?bbox=')
        self.assertContains(response, f'value="{MEXICO}"')
        self.assertContains(response, f'href="?material={self.wool.pk}">Show all areas')

    def test_the_map_has_the_search_this_area_button(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'id="search-area"')
        self.assertNotContains(response, "Only crafts in the chosen map area.")
