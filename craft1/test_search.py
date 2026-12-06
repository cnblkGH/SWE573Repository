from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from . import categories, materials
from .models import Category, Craft, CraftPart, Material, Technique, Tool
from .search import normalize
from .tests import CraftTestBase


class SearchTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.owner.first_name, self.owner.last_name = "Mehmet", "Yıldız"
        self.owner.save()
        woodwork = Category.objects.get(name="Woodwork")
        ceramics = Category.objects.get(name="Ceramics")
        self.kilim = self.make_craft(name="Anatolian kilim", attributes={"Motifs": "stepped diamonds"})
        self.kilim.materials.set([Material.objects.create(name="Wool")])
        self.baglama = self.make_craft(
            name="Bağlama", category=woodwork,
            description="A long-necked lute", how_made="Carved from one block", culture="Anatolian folk music",
        )
        self.baglama.techniques.set([Technique.objects.create(name="carved bowl")])
        self.baglama.tools.set([Tool.objects.create(name="chisel"), Tool.objects.create(name="gouge")])
        self.baglama.materials.set([Material.objects.create(name="Mulberry wood")])
        soundboard = CraftPart.objects.create(craft=self.baglama, name="Soundboard")
        soundboard.materials.set([Material.objects.create(name="Spruce")])
        self.plate = self.make_craft(
            name="Kütahya plate", category=ceramics, author=self.other, description="Painted with tulips",
            how_made="Thrown and painted", culture="Kütahya workshops",
        )
        self.plate.materials.set([Material.objects.create(name="Clay")])

    def list_names(self, query, user=None):
        if user:
            self.client.force_login(user)
        response = self.client.get(reverse("craft_list"), {"q": query})
        self.assertEqual(response.status_code, 200)
        return [craft.name for craft in response.context["page_obj"].object_list]

    def map_names(self, query):
        response = self.client.get(reverse("craft_map_data"), {"q": query})
        return sorted(craft["name"] for craft in response.json()["crafts"])


class NormalizeTests(SearchTestBase):
    def test_accents_and_turkish_letters(self):
        self.assertEqual(normalize("Kütahya Bağlama Yıldız İznik"), "kutahya baglama yildiz iznik")


class SearchTests(SearchTestBase):
    def test_a_part_material_finds_the_craft_and_says_where(self):
        response = self.client.get(reverse("craft_list"), {"q": "spruce"})
        crafts = list(response.context["page_obj"].object_list)
        self.assertEqual([craft.name for craft in crafts], ["Bağlama"])
        self.assertEqual(crafts[0].matched_in, ["part: Soundboard (Spruce)"])
        self.assertContains(response, "Matched in part: Soundboard (Spruce)")

    def test_accents_are_ignored(self):
        self.assertEqual(self.list_names("kutahya"), ["Kütahya plate"])
        self.assertEqual(self.list_names("BAGLAMA"), ["Bağlama"])

    def test_a_small_typo_still_finds_the_name(self):
        self.assertEqual(self.list_names("kilm"), ["Anatolian kilim"])

    def test_part_of_a_word_is_enough(self):
        self.assertEqual(self.list_names("mulber"), ["Bağlama"])

    def test_technique_tools_details_and_maker_fields(self):
        self.assertEqual(self.list_names("gouge"), ["Bağlama"])
        self.assertEqual(self.list_names("carved bowl"), ["Bağlama"])
        self.assertEqual(self.list_names("diamonds"), ["Anatolian kilim"])

    def test_contributor_country_and_category(self):
        self.assertEqual(sorted(self.list_names("yildiz")), ["Anatolian kilim", "Bağlama"])
        self.assertEqual(self.list_names("ceramics"), ["Kütahya plate"])
        self.assertEqual(sorted(self.list_names("turkiye")), ["Anatolian kilim", "Bağlama", "Kütahya plate"])

    def test_every_word_has_to_match(self):
        self.assertEqual(self.list_names("tulips clay"), ["Kütahya plate"])
        self.assertEqual(self.list_names("tulips spruce"), [])

    def test_a_name_match_comes_first(self):
        self.assertEqual(self.list_names("anatolian"), ["Anatolian kilim", "Bağlama"])
        crafts = self.client.get(reverse("craft_list"), {"q": "anatolian"}).context["page_obj"].object_list
        self.assertEqual(crafts[0].matched_in, [])
        self.assertEqual(crafts[1].matched_in, ["culture"])

    def test_hidden_crafts_are_found_only_by_owner_and_staff(self):
        Craft.objects.filter(pk=self.baglama.pk).update(is_hidden=True)
        self.assertEqual(self.list_names("spruce"), [])
        self.assertEqual(self.list_names("spruce", user=self.other), [])
        self.assertEqual(self.list_names("spruce", user=self.owner), ["Bağlama"])
        self.assertEqual(self.list_names("spruce", user=self.staff), ["Bağlama"])

    def test_map_shows_the_same_crafts(self):
        for query in ["spruce", "kutahya", "anatolian", "yildiz"]:
            with self.subTest(query=query):
                self.assertEqual(self.map_names(query), sorted(self.list_names(query)))

    def test_other_filters_still_combine(self):
        response = self.client.get(reverse("craft_list"), {"q": "anatolian", "material": self.kilim.materials.get().pk})
        self.assertEqual([craft.name for craft in response.context["page_obj"].object_list], ["Anatolian kilim"])

    def test_query_count_does_not_grow_with_more_results(self):
        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(reverse("craft_list"), {"q": "turkiye"})
            return len(context.captured_queries)

        small = count()
        for i in range(6):
            craft = self.make_craft(name=f"Rug {i}")
            part = CraftPart.objects.create(craft=craft, name="Fringe")
            part.materials.set([Material.objects.get(name="Wool")])
        self.assertEqual(count(), small)


class SearchStaysCurrentTests(SearchTestBase):
    def test_renaming_a_material(self):
        material = Material.objects.get(name="Spruce")
        material.name = "Fir"
        material.save()
        self.assertEqual(self.list_names("fir"), ["Bağlama"])
        self.assertEqual(self.list_names("spruce"), [])

    def test_adding_a_part(self):
        part = CraftPart.objects.create(craft=self.plate, name="Foot ring")
        part.materials.set([Material.objects.create(name="Kaolin")])
        self.assertEqual(self.list_names("kaolin"), ["Kütahya plate"])

    def test_merging_materials(self):
        typo = Material.objects.create(name="Woll")
        self.plate.materials.add(typo)
        materials.merge(Material.objects.filter(pk=typo.pk), Material.objects.get(name="Wool"))
        self.assertEqual(sorted(self.list_names("wool")), ["Anatolian kilim", "Kütahya plate"])
        self.assertEqual(self.list_names("woll"), [])

    def test_moving_crafts_to_another_category(self):
        pending = Category.objects.create(name="Lutes", suggested_by=self.owner)
        Craft.objects.filter(pk=self.baglama.pk).update(category=pending)
        self.baglama.refresh_from_db()
        self.baglama.save()
        self.assertEqual(self.list_names("lutes"), ["Bağlama"])
        categories.merge(Category.objects.filter(pk=pending.pk), Category.objects.get(name="Woodwork"))
        self.assertEqual(self.list_names("lutes"), [])
        self.assertEqual(self.list_names("woodwork"), ["Bağlama"])

    def test_changing_the_contributors_name(self):
        self.other.first_name = "Hannah"
        self.other.save()
        self.assertEqual(self.list_names("hannah"), ["Kütahya plate"])

    def test_rebuild_command(self):
        Craft.objects.update(search_vector=None)
        self.assertEqual(self.list_names("spruce"), [])
        out = StringIO()
        call_command("rebuild_search", stdout=out)
        self.assertIn("Rebuilt the search text of 3 crafts.", out.getvalue())
        self.assertEqual(self.list_names("spruce"), ["Bağlama"])

    def test_a_new_user_is_not_a_problem(self):
        User.objects.create_user("zeynep", password="test-pass-123")
        self.assertEqual(self.list_names("zeynep"), [])
