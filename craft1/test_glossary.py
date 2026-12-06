from importlib import import_module

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from . import sample, terms
from .forms import get_or_create_materials
from .models import Craft, CraftPart, Material, Technique, Tool
from .test_craft_form import CraftFormTestBase
from .test_sample_data import SampleDataTestBase, test_data
from .tests import CraftTestBase

fill = import_module("craft1.migrations.0012_fill_techniques_tools")


class GroupTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.wood = Material.objects.create(name="Wood", description="The hard material of trees.")
        self.birch = Material.objects.create(name="Birch wood", parent=self.wood, description="Pale wood of the birch tree.")
        self.spruce = Material.objects.create(name="Spruce", parent=self.wood)
        self.steel = Material.objects.create(name="Steel")
        self.knife = self.make_craft(name="Sámi knife")
        self.knife.materials.set([self.steel, self.birch])
        handle = CraftPart.objects.create(craft=self.knife, name="Handle")
        handle.materials.set([self.birch])
        self.baglama = self.make_craft(name="Bağlama")
        self.baglama.materials.set([self.steel])
        soundboard = CraftPart.objects.create(craft=self.baglama, name="Soundboard")
        soundboard.materials.set([self.spruce])
        self.mask = self.make_craft(name="Beaded mask")
        self.mask.materials.set([self.wood])
        self.sword = self.make_craft(name="Sword")
        self.sword.materials.set([self.steel])

    def list_names(self, **params):
        response = self.client.get(reverse("craft_list"), params)
        return sorted(craft.name for craft in response.context["page_obj"].object_list)


class MaterialGroupRuleTests(GroupTestBase):
    def test_a_material_cant_be_a_kind_of_itself(self):
        self.steel.parent = self.steel
        with self.assertRaises(ValidationError):
            self.steel.full_clean()

    def test_the_database_refuses_a_material_that_is_a_kind_of_itself(self):
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Material.objects.filter(pk=self.steel.pk).update(parent=self.steel.pk)

    def test_a_material_cant_be_a_kind_of_a_kind(self):
        material = Material(name="Curly birch", parent=self.birch)
        with self.assertRaises(ValidationError) as caught:
            material.full_clean()
        self.assertIn("Birch wood is itself a kind of Wood", str(caught.exception))

    def test_a_material_with_kinds_cant_become_a_kind(self):
        self.wood.parent = self.steel
        with self.assertRaises(ValidationError) as caught:
            self.wood.full_clean()
        self.assertIn("Wood has kinds of its own", str(caught.exception))

    def test_deleting_a_group_keeps_its_kinds(self):
        self.wood.delete()
        self.birch.refresh_from_db()
        self.assertIsNone(self.birch.parent)


class MaterialGroupFilterTests(GroupTestBase):
    def test_a_group_finds_its_kinds_in_crafts_and_parts(self):
        self.assertEqual(self.list_names(material=self.wood.pk), ["Bağlama", "Beaded mask", "Sámi knife"])

    def test_a_kind_finds_only_its_own_crafts(self):
        self.assertEqual(self.list_names(material=self.birch.pk), ["Sámi knife"])

    def test_the_map_shows_the_same_crafts(self):
        response = self.client.get(reverse("craft_map_data"), {"material": self.wood.pk})
        self.assertEqual(sorted(craft["name"] for craft in response.json()["crafts"]), ["Bağlama", "Beaded mask", "Sámi knife"])

    def test_kinds_are_listed_indented_under_their_group(self):
        response = self.client.get(reverse("craft_list"))
        field = response.context["form"].fields["material"]
        labels = [label for value, label in field.choices if value != ""]
        self.assertEqual(labels, ["Steel", "Wood", " Birch wood", " Spruce"])

    def test_a_group_is_listed_when_only_its_kinds_are_used(self):
        self.mask.materials.set([self.steel])
        response = self.client.get(reverse("craft_list"))
        names = [material.name for material in response.context["form"].fields["material"].queryset]
        self.assertEqual(names, ["Steel", "Wood", "Birch wood", "Spruce"])

    def test_a_typed_material_has_no_group_until_an_admin_sets_one(self):
        oak = get_or_create_materials(["Oak"])[0]
        self.sword.materials.add(oak)
        self.assertIsNone(oak.parent)
        self.assertNotIn("Sword", self.list_names(material=self.wood.pk))
        boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(boss)
        response = self.client.get(reverse("admin:craft1_material_changelist"), {"group": "none"})
        self.assertEqual(sorted(material.name for material in response.context["cl"].result_list), ["Oak", "Steel"])
        response = self.client.post(
            reverse("admin:craft1_material_change", args=[oak.pk]),
            {"name": "Oak", "parent": self.wood.pk, "description": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("Sword", self.list_names(material=self.wood.pk))

    def test_the_admin_offers_only_materials_without_a_group(self):
        boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(boss)
        response = self.client.get(reverse("admin:craft1_material_change", args=[self.wood.pk]))
        choices = response.context["adminform"].form.fields["parent"].queryset
        self.assertEqual(sorted(material.name for material in choices), ["Steel"])


class MaterialGroupSearchTests(GroupTestBase):
    def test_searching_a_group_finds_its_kinds(self):
        drum = self.make_craft(name="Drum")
        drum.materials.set([self.spruce])
        response = self.client.get(reverse("craft_list"), {"q": "wood"})
        crafts = {craft.name: craft for craft in response.context["page_obj"].object_list}
        self.assertEqual(set(crafts), {"Sámi knife", "Bağlama", "Beaded mask", "Drum"})
        self.assertEqual(crafts["Drum"].matched_in, ["material: Spruce (a kind of wood)"])
        self.assertEqual(crafts["Bağlama"].matched_in, ["part: Soundboard (Spruce)"])

    def test_renaming_a_group_updates_the_search(self):
        self.wood.name = "Timber"
        self.wood.save()
        response = self.client.get(reverse("craft_list"), {"q": "timber"})
        names = sorted(craft.name for craft in response.context["page_obj"].object_list)
        self.assertEqual(names, ["Bağlama", "Beaded mask", "Sámi knife"])

    def test_techniques_and_tools_are_searched(self):
        self.knife.techniques.set([Technique.objects.create(name="duodji")])
        self.knife.tools.set([Tool.objects.create(name="awl")])
        response = self.client.get(reverse("craft_list"), {"q": "awl"})
        crafts = list(response.context["page_obj"].object_list)
        self.assertEqual([craft.name for craft in crafts], ["Sámi knife"])
        self.assertEqual(crafts[0].matched_in, ["tool: awl"])
        self.assertEqual(self.list_names(q="duodji"), ["Sámi knife"])

    def test_renaming_a_tool_updates_the_search(self):
        awl = Tool.objects.create(name="awl")
        self.knife.tools.set([awl])
        awl.name = "pricker"
        awl.save()
        self.assertEqual(self.list_names(q="pricker"), ["Sámi knife"])


class TermFormTests(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)
        self.saw = Tool.objects.create(name="saw")

    def test_typed_names_use_existing_entries_in_any_case(self):
        response = self.client.post(
            reverse("craft_add"),
            self.form_data(technique_names="Stone carving, stone  carving", tool_names="Saw, file"),
        )
        self.assertEqual(response.status_code, 302)
        craft = Craft.objects.get(name="Iznik Tile")
        self.assertEqual(list(craft.tools.values_list("name", flat=True)), ["file", "saw"])
        self.assertEqual(Tool.objects.filter(name__iexact="saw").count(), 1)
        self.assertEqual(list(craft.techniques.values_list("name", flat=True)), ["Stone carving"])

    def test_the_edit_form_shows_the_names_and_the_suggestions(self):
        craft = self.make_craft()
        craft.materials.set([self.material])
        craft.tools.set([self.saw, Tool.objects.create(name="file")])
        response = self.client.get(reverse("craft_edit", args=[craft.pk]))
        self.assertEqual(response.context["form"]["tool_names"].value(), "file, saw")
        self.assertContains(response, 'data-tags="true"')
        self.assertContains(response, "&quot;saw&quot;")

    def test_removing_every_tool(self):
        craft = self.make_craft()
        craft.tools.set([self.saw])
        photo = self.make_photo(craft)
        response = self.client.post(reverse("craft_edit", args=[craft.pk]), self.edit_data([photo], tool_names=""))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(craft.tools.count(), 0)
        self.assertTrue(Tool.objects.filter(pk=self.saw.pk).exists())

    def test_too_long_names_are_refused(self):
        response = self.client.post(reverse("craft_add"), self.form_data(technique_names="x" * 101))
        self.assertEqual(response.status_code, 200)
        self.assertIn("technique names can be at most 100 characters", str(response.context["form"].errors))

    def test_kinds_are_grouped_under_their_group_in_the_form(self):
        wood = Material.objects.create(name="Wood")
        Material.objects.create(name="Birch wood", parent=wood)
        response = self.client.get(reverse("craft_add"))
        choices = response.context["form"].material_choices()
        self.assertEqual([choice.choice_label for choice in choices["single"]], ["Clay"])
        group, kinds = choices["groups"][0]
        self.assertEqual((group.choice_label, [kind.choice_label for kind in kinds]), ("Wood", ["Birch wood"]))
        self.assertContains(response, 'aria-label="Kinds of Wood"')
        toggle = f'aria-controls="kinds-{group.id_for_label}"'
        self.assertContains(response, toggle)
        self.assertContains(response, f'id="kinds-{group.id_for_label}"')


class CraftPageTermTests(GroupTestBase):
    def test_terms_with_a_description_open_a_popover(self):
        self.knife.techniques.set([Technique.objects.create(name="duodji", description="Sámi handicraft.")])
        self.knife.tools.set([Tool.objects.create(name="awl")])
        response = self.client.get(self.knife.get_absolute_url())
        self.assertContains(response, 'data-bs-title="Birch wood" data-bs-content="A kind of wood. Pale wood of the birch tree."')
        self.assertContains(response, 'data-bs-content="Sámi handicraft."')
        self.assertContains(response, '<span class="material-tag">awl</span>', html=True)
        self.assertContains(response, '<span class="material-tag">Steel</span>', html=True)
        self.assertContains(response, reverse("glossary"))

    def test_the_query_count_does_not_grow_with_the_terms(self):
        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(self.knife.get_absolute_url())
            return len(context.captured_queries)

        small = count()
        self.knife.tools.set([Tool.objects.create(name=f"tool {number}") for number in range(5)])
        self.knife.materials.add(self.spruce, self.wood)
        self.assertEqual(count(), small)


class GlossaryTests(GroupTestBase):
    def setUp(self):
        super().setUp()
        carving = Technique.objects.create(name="carving", description="Cutting away material.")
        self.knife.techniques.set([carving])
        self.mask.techniques.set([carving])
        self.knife.tools.set([Tool.objects.create(name="awl")])
        self.sword.techniques.set([Technique.objects.create(name="secret technique")])
        Craft.objects.filter(pk=self.sword.pk).update(is_hidden=True)

    def sections(self, user=None):
        if user:
            self.client.force_login(user)
        response = self.client.get(reverse("glossary"))
        self.assertEqual(response.status_code, 200)
        return response, {key: entries for key, _, _, entries in response.context["sections"]}

    def test_each_entry_once_with_only_visible_crafts(self):
        response, sections = self.sections()
        self.assertEqual([entry.name for entry in sections["techniques"]], ["carving"])
        carving = sections["techniques"][0]
        self.assertEqual([craft.name for craft in carving.glossary_crafts], ["Beaded mask", "Sámi knife"])
        materials = sections["materials"]
        self.assertEqual([entry.name for entry in materials], ["Steel", "Wood", "Birch wood", "Spruce"])
        self.assertEqual([craft.name for craft in materials[0].glossary_crafts], ["Bağlama", "Sámi knife"])
        self.assertEqual([craft.name for craft in materials[2].glossary_crafts], ["Sámi knife"])
        self.assertEqual([kind.name for kind in materials[1].used_kinds], ["Birch wood", "Spruce"])
        self.assertNotContains(response, "Sword")
        self.assertNotContains(response, "secret technique")
        self.assertContains(response, "Cutting away material.")

    def test_the_owner_sees_their_hidden_craft(self):
        response, sections = self.sections(self.owner)
        self.assertEqual([entry.name for entry in sections["techniques"]], ["carving", "secret technique"])
        self.assertContains(response, "Sword")

    def test_the_footer_links_to_the_glossary(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{reverse("glossary")}"')

    def test_the_query_count_does_not_grow_with_more_crafts(self):
        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(reverse("glossary"))
            return len(context.captured_queries)

        small = count()
        for number in range(5):
            craft = self.make_craft(name=f"Knife {number}")
            craft.materials.set([self.birch, self.steel])
            craft.tools.set([Tool.objects.create(name=f"tool {number}")])
            part = CraftPart.objects.create(craft=craft, name="Blade")
            part.materials.set([self.steel])
        self.assertEqual(count(), small)


class TermMergeTests(GroupTestBase):
    def setUp(self):
        super().setUp()
        self.saw = Tool.objects.create(name="saw")
        self.hand_saw = Tool.objects.create(name="hand saw")
        self.knife.tools.set([self.hand_saw])
        self.mask.tools.set([self.saw, self.hand_saw])
        self.client.force_login(User.objects.create_superuser("boss", password="test-pass-123"))

    def test_merging_two_tools_moves_every_craft(self):
        response = self.client.post(
            reverse("admin:craft1_tool_changelist"),
            {"action": "merge_entries", "_selected_action": [str(self.hand_saw.pk)], "apply": "Merge", "entry": self.saw.pk},
        )
        self.assertEqual(response.status_code, 302)
        messages = [str(message) for message in get_messages(response.wsgi_request)]
        self.assertIn("1 tool(s) merged into saw: 2 craft(s) updated.", messages)
        self.assertFalse(Tool.objects.filter(pk=self.hand_saw.pk).exists())
        self.assertEqual(list(self.knife.tools.all()), [self.saw])
        self.assertEqual(list(self.mask.tools.all()), [self.saw])

    def test_the_first_step_asks_which_to_keep(self):
        response = self.client.post(
            reverse("admin:craft1_technique_changelist"),
            {"action": "merge_entries", "_selected_action": [str(Technique.objects.create(name="carving").pk)]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Keep this technique")

    def test_merging_a_group_moves_its_kinds(self):
        timber = Material.objects.create(name="Timber")
        oak = Material.objects.create(name="Oak", parent=timber)
        terms.merge(Material.objects.filter(pk=timber.pk), self.wood)
        oak.refresh_from_db()
        self.assertEqual(oak.parent, self.wood)

    def test_merging_into_a_kind_moves_the_kinds_to_its_group(self):
        timber = Material.objects.create(name="Timber")
        oak = Material.objects.create(name="Oak", parent=timber)
        terms.merge(Material.objects.filter(pk=timber.pk), self.birch)
        oak.refresh_from_db()
        self.assertEqual(oak.parent, self.wood)

    def test_merging_a_group_into_one_of_its_kinds(self):
        terms.merge(Material.objects.filter(pk=self.wood.pk), self.birch)
        self.birch.refresh_from_db()
        self.spruce.refresh_from_db()
        self.assertIsNone(self.birch.parent)
        self.assertEqual(self.spruce.parent, self.birch)
        self.assertEqual(list(self.mask.materials.all()), [self.birch])


def glossary_data():
    data = test_data()
    data["crafts"][0]["technique"] = "slit tapestry weaving"
    data["crafts"][0]["tools"] = "upright loom, beater comb"
    data["crafts"][1]["materials"] = ["Steel", "Wood"]
    data["glossary"] = {
        "techniques": {"slit tapestry weaving": "Tapestry weaving with slits between colours."},
        "tools": {"upright loom": "A loom that stands upright."},
        "materials": {
            "Wood": "The hard material of trees.",
            "Birch wood": {"description": "Pale wood.", "kind_of": "Wood"},
        },
    }
    return data


class SampleGlossaryTests(SampleDataTestBase):
    def test_loading_fills_in_descriptions_and_groups(self):
        self.write(glossary_data())
        output = self.run_command()
        self.assertIn("4 descriptions", output)
        rug = Craft.objects.get(name="Test rug")
        self.assertEqual(list(rug.techniques.values_list("name", flat=True)), ["slit tapestry weaving"])
        self.assertEqual(list(rug.tools.values_list("name", flat=True)), ["beater comb", "upright loom"])
        self.assertEqual(Technique.objects.get().description, "Tapestry weaving with slits between colours.")
        self.assertEqual(Tool.objects.get(name="beater comb").description, "")
        birch = Material.objects.get(name="Birch wood")
        self.assertEqual((birch.description, birch.parent.name), ("Pale wood.", "Wood"))
        self.assertEqual(
            list(Craft.objects.with_material(Material.objects.get(name="Wood")).values_list("name", flat=True)),
            ["Test knife"],
        )

    def test_update_fills_in_only_what_is_empty(self):
        self.run_command()
        Material.objects.filter(name="Birch wood").update(description="Written by an admin.")
        self.write(glossary_data())
        output = self.run_command("--update")
        self.assertIn("filled in 4 glossary entries.", output)
        birch = Material.objects.get(name="Birch wood")
        self.assertEqual((birch.description, birch.parent.name), ("Written by an admin.", "Wood"))
        self.assertIn("Nothing to update", self.run_command("--update"))

    def test_a_group_set_by_an_admin_is_kept(self):
        self.run_command()
        steel = Material.objects.get(name="Steel")
        Material.objects.filter(name="Birch wood").update(parent=steel)
        self.write(glossary_data())
        self.run_command("--update")
        self.assertEqual(Material.objects.get(name="Birch wood").parent, steel)

    def test_broken_groups_are_reported(self):
        data = glossary_data()
        data["glossary"]["materials"]["Birch wood"]["kind_of"] = "Timber"
        data["glossary"]["materials"]["Curly birch"] = {"description": "", "kind_of": "Birch wood"}
        data["glossary"]["tools"]["awl"] = {"description": "", "kind_of": "upright loom"}
        problems = sample.validate(data, self.folder / "photos", with_photos=False)
        self.assertIn('Glossary "Birch wood": "Timber" must be another material in the glossary.', problems)
        self.assertIn('Glossary "awl": only materials can be a kind of another.', problems)
        data["glossary"]["materials"]["Birch wood"]["kind_of"] = "Wood"
        del data["glossary"]["tools"]["awl"]
        problems = sample.validate(data, self.folder / "photos", with_photos=False)
        self.assertEqual(problems, ['Glossary "Curly birch": "Birch wood" is itself a kind of another material.'])

    def test_every_term_in_the_real_file_has_a_description(self):
        data = sample.read(sample.DEFAULT_FILE)
        glossary = data["glossary"]
        for item in data["crafts"]:
            for section, key in [("techniques", "technique"), ("tools", "tools")]:
                for name in sample.term_names(item, key):
                    with self.subTest(section=section, name=name):
                        self.assertTrue(glossary[section].get(name))
            names = item["materials"] + [name for part in item.get("parts", []) for name in part["materials"]]
            for name in names:
                with self.subTest(material=name):
                    self.assertTrue(sample.glossary_entry(glossary["materials"].get(name))[0])

    def test_the_real_file_groups(self):
        data = sample.read(sample.DEFAULT_FILE)
        groups = {}
        for name, value in data["glossary"]["materials"].items():
            kind_of = sample.glossary_entry(value)[1]
            if kind_of:
                groups.setdefault(kind_of, []).append(name)
        self.assertEqual(groups, {
            "Wood": ["Birch wood", "Copal wood", "Juniper wood", "Mulberry wood", "Spruce"],
            "Wool": ["Alpaca wool"],
            "Glass": ["Glass beads"],
            "Silk": ["Silk thread"],
            "Paint": ["Acrylic paint"],
        })


class DataMigrationTests(TestCase):
    def test_names_are_split_and_joined_in_any_case(self):
        self.assertEqual(fill.split_names(" saw,  Saw , hand  saw,,"), ["saw", "hand saw"])
        self.assertEqual(fill.split_names(""), [])

    def test_existing_entries_are_reused(self):
        saw = Tool.objects.create(name="saw")
        entries = fill.entries(Tool, ["Saw", "file"])
        self.assertEqual(entries, [saw, Tool.objects.get(name="file")])
