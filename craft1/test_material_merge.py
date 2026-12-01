from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.urls import reverse

from .models import CraftPart, Material
from .tests import CraftTestBase

CHANGELIST = "admin:craft1_material_changelist"


class MaterialMergeTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(self.boss)
        self.url = reverse(CHANGELIST)
        self.wool = Material.objects.create(name="Wool")
        self.typo = Material.objects.create(name="Woll")
        self.cotton = Material.objects.create(name="Cotton")
        self.rug = self.make_craft(name="Rug")
        self.rug.materials.set([self.typo])
        self.bag = self.make_craft(name="Bag")
        self.bag.materials.set([self.wool, self.typo])
        self.hat = self.make_craft(name="Hat")
        self.hat.materials.set([self.cotton])
        self.tassel = CraftPart.objects.create(craft=self.hat, name="Tassel")
        self.tassel.materials.set([self.typo])

    def act(self, selected, **extra):
        data = {"action": "merge_materials", "_selected_action": [str(material.pk) for material in selected]}
        data.update(extra)
        return self.client.post(self.url, data)

    def merge(self, selected, keep):
        return self.act(selected, apply="Merge", material=keep.pk)

    def messages(self, response):
        return [str(message) for message in get_messages(response.wsgi_request)]


class MaterialListTests(MaterialMergeTestBase):
    def test_non_staff_cant_open_the_admin(self):
        self.client.force_login(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response.url)

    def test_list_shows_how_many_crafts_and_parts_use_each(self):
        response = self.client.get(self.url)
        rows = {material.name: material for material in response.context["cl"].result_list}
        self.assertEqual((rows["Woll"].craft_total, rows["Woll"].part_total), (2, 1))
        self.assertEqual((rows["Wool"].craft_total, rows["Wool"].part_total), (1, 0))


class MaterialMergeTests(MaterialMergeTestBase):
    def test_first_step_asks_which_to_keep_and_changes_nothing(self):
        response = self.act([self.wool, self.typo])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Keep this material")
        self.assertContains(response, "Woll: used by 2 craft(s) and 1 part(s)")
        self.assertTrue(Material.objects.filter(pk=self.typo.pk).exists())

    def test_merge_moves_the_material_on_crafts_and_parts(self):
        response = self.merge([self.wool, self.typo], self.wool)
        self.assertEqual(response.status_code, 302)
        self.assertIn("1 material(s) merged into Wool: 2 craft(s) and 1 part(s) updated.", self.messages(response))
        self.assertFalse(Material.objects.filter(pk=self.typo.pk).exists())
        self.assertEqual(list(self.rug.materials.all()), [self.wool])
        self.assertEqual(list(self.bag.materials.all()), [self.wool])
        self.assertEqual(list(self.tassel.materials.all()), [self.wool])
        self.assertEqual(list(self.hat.materials.all()), [self.cotton])

    def test_the_kept_material_doesnt_have_to_be_selected(self):
        self.merge([self.typo], self.wool)
        self.assertFalse(Material.objects.filter(pk=self.typo.pk).exists())
        self.assertEqual(list(self.rug.materials.all()), [self.wool])

    def test_only_the_kept_material_selected_merges_nothing(self):
        response = self.merge([self.wool], self.wool)
        self.assertIn("Nothing to merge: only Wool was selected.", self.messages(response))
        self.assertTrue(Material.objects.filter(pk=self.wool.pk).exists())
        self.assertEqual(set(self.bag.materials.all()), {self.wool, self.typo})

    def test_a_material_to_keep_is_required(self):
        response = self.act([self.typo], apply="Merge")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("material"))
        self.assertTrue(Material.objects.filter(pk=self.typo.pk).exists())

    def test_material_filter_finds_the_crafts_after_merging(self):
        self.merge([self.typo], self.wool)
        self.client.logout()
        response = self.client.get(reverse("craft_list"), {"material": self.wool.pk})
        for name in ["Rug", "Bag", "Hat"]:
            self.assertContains(response, name)
        choices = list(response.context["form"].fields["material"].queryset)
        self.assertNotIn("Woll", [material.name for material in choices])
