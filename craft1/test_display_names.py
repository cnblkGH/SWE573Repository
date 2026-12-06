from django.contrib.auth.models import User
from django.test import SimpleTestCase
from django.urls import reverse

from .models import CraftStory
from .templatetags.people import display_name
from .tests import CraftTestBase


class DisplayNameFilterTests(SimpleTestCase):
    def test_full_name(self):
        user = User(username="sample-aylin", first_name="Aylin", last_name="Demir")
        self.assertEqual(display_name(user), "Aylin Demir")

    def test_first_name_only(self):
        self.assertEqual(display_name(User(username="ayse", first_name="Ayşe")), "Ayşe")

    def test_username_without_a_name(self):
        self.assertEqual(display_name(User(username="ayse")), "ayse")

    def test_no_user(self):
        self.assertEqual(display_name(None), "deleted user")


class DisplayNameOnPagesTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.owner.first_name = "Ayşe"
        self.owner.last_name = "Kaya"
        self.owner.save()
        self.craft = self.make_craft()
        self.story = CraftStory.objects.create(craft=self.craft, author=self.other, text="I saw one in Konya.")

    def test_craft_page_shows_the_contributor_name(self):
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, "Ayşe Kaya</a> ·")
        self.assertNotContains(response, ">ayse</a>")

    def test_story_by_a_user_without_a_name_shows_the_username(self):
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, "mehmet</a> ·")

    def test_report_form_shows_the_story_author_name(self):
        self.other.first_name = "Mehmet"
        self.other.last_name = "Yılmaz"
        self.other.save()
        self.client.login(username="ayse", password="test-pass-123")
        response = self.client.get(reverse("report_story", args=[self.story.pk]))
        self.assertContains(response, "By Mehmet Yılmaz about")
