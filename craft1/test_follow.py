from datetime import timedelta

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from .models import Craft, CraftStory, Follow
from .tests import CraftTestBase


class FollowTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.aylin = User.objects.create_user("aylin", password="test-pass-123", first_name="Aylin", last_name="Demir")
        self.client.force_login(self.owner)
        self.start = timezone.now() - timedelta(days=10)

    def make(self, name, author, days):
        craft = self.make_craft(name=name, author=author)
        Craft.objects.filter(pk=craft.pk).update(created_at=self.start + timedelta(days=days))
        return craft

    def story(self, craft, author, days, **extra):
        story = CraftStory.objects.create(craft=craft, author=author, text=f"Story about {craft.name}", **extra)
        CraftStory.objects.filter(pk=story.pk).update(created_at=self.start + timedelta(days=days))
        return story

    def follow(self, person):
        return self.client.post(reverse("follow", args=[person.username]))

    def unfollow(self, person):
        return self.client.post(reverse("unfollow", args=[person.username]))

    def feed(self, **params):
        response = self.client.get(reverse("feed"), params)
        self.assertEqual(response.status_code, 200)
        return [(kind, getattr(item, "name", None) or item.text) for kind, item in response.context["items"]]

    def messages(self, response):
        return [str(message) for message in get_messages(response.wsgi_request)]


class FollowTests(FollowTestBase):
    def test_following_from_the_profile(self):
        response = self.follow(self.aylin)
        self.assertRedirects(response, reverse("profile", args=["aylin"]))
        self.assertTrue(Follow.objects.filter(follower=self.owner, followed=self.aylin).exists())
        self.assertIn("You now follow Aylin Demir. Their new crafts and stories appear in your feed.", self.messages(response))

    def test_following_twice_keeps_one(self):
        self.follow(self.aylin)
        response = self.follow(self.aylin)
        self.assertEqual(Follow.objects.count(), 1)
        self.assertIn("You already follow Aylin Demir.", self.messages(response))

    def test_following_yourself_is_refused(self):
        response = self.follow(self.owner)
        self.assertEqual(Follow.objects.count(), 0)
        self.assertIn("You can't follow yourself.", self.messages(response))

    def test_the_database_refuses_yourself_and_twice(self):
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Follow.objects.create(follower=self.owner, followed=self.owner)
        Follow.objects.create(follower=self.owner, followed=self.aylin)
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Follow.objects.create(follower=self.owner, followed=self.aylin)

    def test_unfollowing(self):
        self.follow(self.aylin)
        response = self.unfollow(self.aylin)
        self.assertFalse(Follow.objects.exists())
        self.assertIn("You no longer follow Aylin Demir.", self.messages(response))

    def test_only_post_is_accepted(self):
        response = self.client.get(reverse("follow", args=["aylin"]))
        self.assertEqual(response.status_code, 405)
        self.assertFalse(Follow.objects.exists())

    def test_visitors_are_sent_to_log_in(self):
        self.client.logout()
        response = self.follow(self.aylin)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(Follow.objects.exists())
        response = self.client.get(reverse("feed"))
        self.assertRedirects(response, f'{reverse("login")}?next={reverse("feed")}')

    def test_the_profile_shows_the_button_and_the_counts(self):
        Follow.objects.create(follower=self.other, followed=self.aylin)
        url = reverse("profile", args=["aylin"])
        response = self.client.get(url)
        self.assertContains(response, "1 follower")
        self.assertContains(response, f'action="{reverse("follow", args=["aylin"])}"')
        self.follow(self.aylin)
        response = self.client.get(url)
        self.assertContains(response, "2 followers")
        self.assertContains(response, f'action="{reverse("unfollow", args=["aylin"])}"')
        own = self.client.get(reverse("profile", args=[self.owner.username]))
        self.assertContains(own, "following 1")
        self.assertNotContains(own, f'action="{reverse("follow", args=[self.owner.username])}"')
        self.client.logout()
        self.assertContains(self.client.get(url), "Log in to follow")

    def test_a_deleted_account_removes_its_follows(self):
        self.follow(self.aylin)
        self.aylin.delete()
        self.assertFalse(Follow.objects.exists())


class FeedTests(FollowTestBase):
    def setUp(self):
        super().setUp()
        self.felt = self.make("Felt panel", self.aylin, 1)
        self.others = self.make("Other rug", self.other, 2)
        self.story(self.others, self.aylin, 3)
        self.follow(self.aylin)

    def test_new_items_of_followed_people_newest_first(self):
        self.make("Copper tray", self.aylin, 5)
        self.assertEqual(self.feed(), [
            ("craft", "Copper tray"),
            ("story", "Story about Other rug"),
            ("craft", "Felt panel"),
        ])

    def test_hidden_items_never_appear(self):
        Craft.objects.filter(pk=self.felt.pk).update(is_hidden=True)
        self.story(self.felt, self.other, 4)
        hidden_craft_story = self.story(self.make("Hidden bowl", self.other, 5), self.aylin, 6)
        Craft.objects.filter(pk=hidden_craft_story.craft_id).update(is_hidden=True)
        self.story(self.make("Bag", self.other, 7), self.aylin, 8, is_hidden=True)
        expected = [("story", "Story about Other rug")]
        self.assertEqual(self.feed(), expected)
        Follow.objects.create(follower=self.staff, followed=self.aylin)
        self.client.force_login(self.staff)
        self.assertEqual(self.feed(), expected)

    def test_unfollowing_removes_their_items(self):
        self.unfollow(self.aylin)
        self.assertEqual(self.feed(), [])

    def test_an_empty_feed_says_how_to_follow(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("feed"))
        self.assertContains(response, "Your feed is empty.")
        self.assertContains(response, f'href="{reverse("craft_list")}"')

    def test_the_feed_is_paginated(self):
        for number in range(20):
            self.make(f"Rug {number}", self.aylin, 10 + number)
        self.assertEqual(len(self.feed()), 20)
        self.assertEqual(self.feed(page="2"), [("story", "Story about Other rug"), ("craft", "Felt panel")])

    def test_the_query_count_does_not_grow(self):
        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(reverse("feed"))
            return len(context.captured_queries)

        small = count()
        for number in range(5):
            craft = self.make(f"Rug {number}", self.aylin, 10 + number)
            self.story(craft, self.aylin, 20 + number)
        self.assertEqual(count(), small)

    def test_the_header_links_to_the_feed_when_logged_in(self):
        self.assertContains(self.client.get(reverse("home")), f'href="{reverse("feed")}"')
        self.client.logout()
        self.assertNotContains(self.client.get(reverse("home")), f'href="{reverse("feed")}"')
