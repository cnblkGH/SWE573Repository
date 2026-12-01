from django.urls import reverse

from .tests import CraftTestBase


class HomeIntroTests(CraftTestBase):
    def get_home(self, hidden_cookie=None):
        if hidden_cookie is not None:
            self.client.cookies["intro_hidden"] = hidden_cookie
        return self.client.get(reverse("home"))

    def test_new_visitor_sees_the_intro(self):
        response = self.get_home()
        self.assertFalse(response.context["intro_hidden"])
        self.assertContains(response, "Welcome to Indigenous Crafts Showcase")
        self.assertContains(response, 'data-cookie="intro_hidden">')
        self.assertContains(response, 'id="intro-hide"')
        self.assertContains(response, 'id="intro-show" hidden>')

    def test_counts_only_public_crafts(self):
        self.make_craft(name="Kilim")
        self.make_craft(name="Huipil", country="GT", author=self.other)
        self.make_craft(name="Chullo", country="PE")
        self.make_craft(name="Draft", country="MX", author=self.staff, is_hidden=True)
        response = self.get_home()
        self.assertContains(response, "3 crafts from 3 countries, shared by 2 contributors.")

    def test_counts_use_the_singular(self):
        self.make_craft()
        response = self.get_home()
        self.assertContains(response, "1 craft from 1 country, shared by 1 contributor.")

    def test_no_counts_without_public_crafts(self):
        self.make_craft(is_hidden=True)
        self.client.force_login(self.owner)
        response = self.get_home()
        self.assertContains(response, "Welcome to Indigenous Crafts Showcase")
        self.assertNotContains(response, "shared by")

    def test_visitor_is_asked_to_register(self):
        response = self.get_home()
        self.assertContains(response, f'<a href="{reverse("register")}">register</a> to add crafts and stories')
        self.assertNotContains(response, f'<a href="{reverse("craft_add")}">add a craft</a>')

    def test_logged_in_user_is_asked_to_add_a_craft(self):
        self.client.force_login(self.owner)
        response = self.get_home()
        self.assertContains(response, f'<a href="{reverse("craft_add")}">add a craft</a>')
        self.assertNotContains(response, f'<a href="{reverse("register")}">register</a>')

    def test_hidden_cookie_hides_the_intro(self):
        response = self.get_home(hidden_cookie="1")
        self.assertTrue(response.context["intro_hidden"])
        self.assertContains(response, 'data-cookie="intro_hidden" hidden>')
        self.assertContains(response, 'id="intro-show">')

    def test_other_cookie_values_show_the_intro(self):
        response = self.get_home(hidden_cookie="yes")
        self.assertFalse(response.context["intro_hidden"])
        self.assertContains(response, 'data-cookie="intro_hidden">')

    def test_list_page_has_no_intro(self):
        response = self.client.get(reverse("craft_list"))
        self.assertNotContains(response, 'id="intro"')
        self.assertNotContains(response, "Welcome to Indigenous Crafts Showcase")
