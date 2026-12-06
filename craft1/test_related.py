from django.db import connection
from django.test.utils import CaptureQueriesContext

from .models import Craft, Material, Technique, Tool
from .tests import CraftTestBase


class RelatedTestBase(CraftTestBase):
    def term(self, model, name):
        return model.objects.get_or_create(name=name)[0]

    def craft(self, name, techniques=(), tools=(), materials=(), **extra):
        craft = self.make_craft(name=name, **extra)
        craft.techniques.set([self.term(Technique, item) for item in techniques])
        craft.tools.set([self.term(Tool, item) for item in tools])
        craft.materials.set([self.term(Material, item) for item in materials])
        return craft

    def related(self, craft, user=None):
        if user:
            self.client.force_login(user)
        response = self.client.get(craft.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        return response, [other.name for other in response.context["related"]]


class RelatedTests(RelatedTestBase):
    def setUp(self):
        super().setUp()
        self.huipil = self.craft(
            "Huipil", ["backstrap weaving", "two-faced brocade"], ["backstrap loom", "pick", "needle"], ["Cotton"], country="GT",
        )
        self.chinchero = self.craft(
            "Chinchero textile", ["backstrap weaving"], ["backstrap loom", "drop spindle", "pick"], ["Wool", "Alpaca wool"], country="PE",
        )
        self.kente = self.craft("Kente cloth", ["strip weaving"], ["shuttle"], ["Cotton", "Silk"], country="GH")
        self.suzani = self.craft("Suzani", ["embroidery"], ["needle"], ["Cotton", "Silk thread"], country="UZ")
        self.bowl = self.craft("Bowl", ["wood firing"], ["kiln"], ["Clay"], country="JP")

    def test_a_shared_technique_comes_before_a_shared_material(self):
        response, names = self.related(self.huipil)
        self.assertEqual(names, ["Chinchero textile", "Suzani", "Kente cloth"])
        chinchero = response.context["related"][0]
        self.assertEqual(chinchero.shared, [
            "Same technique: backstrap weaving",
            "Tools: backstrap loom, pick",
        ])
        self.assertContains(response, "Same technique: backstrap weaving")

    def test_the_craft_itself_and_unrelated_crafts_are_left_out(self):
        _, names = self.related(self.huipil)
        self.assertNotIn("Huipil", names)
        self.assertNotIn("Bowl", names)

    def test_nothing_is_shown_without_matches(self):
        response, names = self.related(self.bowl)
        self.assertEqual(names, [])
        self.assertNotContains(response, "Related crafts")

    def test_the_same_country_is_a_smaller_bonus(self):
        self.craft("Rug", materials=["Clay"], country="TR")
        self.craft("Pot", materials=["Clay"], country="JP")
        response, names = self.related(self.bowl)
        self.assertEqual(names, ["Pot", "Rug"])
        self.assertIn("Also from Japan", response.context["related"][0].shared)

    def test_hidden_crafts_are_never_shown_to_other_users(self):
        Craft.objects.filter(pk=self.chinchero.pk).update(is_hidden=True, author=self.other)
        for user in [None, self.owner, self.staff]:
            with self.subTest(user=user):
                if user:
                    self.client.force_login(user)
                else:
                    self.client.logout()
                _, names = self.related(self.huipil)
                self.assertNotIn("Chinchero textile", names)
        _, names = self.related(self.huipil, self.other)
        self.assertIn("Chinchero textile", names)


class LimitTests(RelatedTestBase):
    def test_at_most_six_each_once(self):
        main = self.craft("Main", ["weaving"], ["loom", "comb"], ["Wool", "Cotton"])
        for number in range(8):
            self.craft(f"Rug {number}", ["weaving"], ["loom", "comb"], ["Wool", "Cotton"])
        _, names = self.related(main)
        self.assertEqual(len(names), 6)
        self.assertEqual(len(set(names)), 6)

    def test_the_query_count_does_not_grow(self):
        main = self.craft("Main", ["weaving"], ["loom"], ["Wool"])
        self.craft("Rug", ["weaving"], ["loom"], ["Wool"])

        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(main.get_absolute_url())
            return len(context.captured_queries)

        small = count()
        for number in range(5):
            self.craft(f"Rug {number}", ["weaving"], ["loom"], ["Wool"])
        self.assertEqual(count(), small)
