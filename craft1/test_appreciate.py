from django.contrib.auth.models import User
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import Appreciation, Craft
from .tests import CraftTestBase


class AppreciateTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.url = reverse("appreciate", args=[self.craft.pk])
        self.back_url = reverse("unappreciate", args=[self.craft.pk])

    def appreciate(self, user=None):
        self.client.force_login(user or self.other)
        return self.client.post(self.url)


class AppreciateTests(AppreciateTestBase):
    def test_appreciating_a_craft(self):
        response = self.appreciate()
        self.assertRedirects(response, f"{self.craft.get_absolute_url()}#appreciate")
        self.assertTrue(Appreciation.objects.filter(user=self.other, craft=self.craft).exists())
        page = self.client.get(self.craft.get_absolute_url())
        self.assertContains(page, "1 appreciation")
        self.assertContains(page, "Appreciated")

    def test_appreciating_twice_keeps_one(self):
        self.appreciate()
        self.appreciate()
        self.assertEqual(Appreciation.objects.count(), 1)
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Appreciation.objects.create(user=self.other, craft=self.craft)

    def test_taking_it_back_lowers_the_count(self):
        self.appreciate(self.staff)
        self.appreciate()
        self.assertContains(self.client.get(self.craft.get_absolute_url()), "2 appreciations")
        self.client.post(self.back_url)
        self.assertEqual(Appreciation.objects.count(), 1)
        self.assertContains(self.client.get(self.craft.get_absolute_url()), "1 appreciation")

    def test_visitors_are_asked_to_log_in(self):
        response = self.client.post(self.url)
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(Appreciation.objects.exists())
        self.assertContains(self.client.get(self.craft.get_absolute_url()), "Log in to appreciate")

    def test_owners_cant_appreciate_their_own_craft(self):
        self.appreciate(self.owner)
        self.assertFalse(Appreciation.objects.exists())
        page = self.client.get(self.craft.get_absolute_url())
        self.assertContains(page, "0 appreciations")
        self.assertNotContains(page, f'action="{self.url}"')

    def test_only_post_is_accepted(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_a_hidden_craft_cant_be_appreciated_by_others(self):
        Craft.objects.filter(pk=self.craft.pk).update(is_hidden=True)
        self.assertEqual(self.appreciate().status_code, 404)

    def test_appreciations_go_with_the_account(self):
        self.appreciate()
        self.other.delete()
        self.assertFalse(Appreciation.objects.exists())


class AppreciationCountTests(AppreciateTestBase):
    def test_the_count_is_shown_on_the_cards(self):
        self.appreciate()
        self.appreciate(self.staff)
        response = self.client.get(reverse("craft_list"))
        crafts = {craft.name: craft for craft in response.context["page_obj"].object_list}
        self.assertEqual(crafts["Kilim"].appreciation_count, 2)
        self.assertContains(response, "2 appreciations")
        profile = self.client.get(reverse("profile", args=[self.owner.username]))
        self.assertContains(profile, "2 appreciations")

    def test_the_list_query_count_does_not_grow_with_the_counts(self):
        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(reverse("craft_list"))
            return len(context.captured_queries)

        self.client.logout()
        small = count()
        for number in range(5):
            user = User.objects.create_user(f"fan{number}", password="test-pass-123")
            Appreciation.objects.create(user=user, craft=self.craft)
            craft = self.make_craft(name=f"Rug {number}")
            Appreciation.objects.create(user=user, craft=craft)
        self.assertEqual(count(), small)
