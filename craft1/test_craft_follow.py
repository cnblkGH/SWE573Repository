from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from .models import Comment, Craft, CraftFollow, CraftStory, Follow
from .test_craft_form import CraftFormTestBase, make_image


class CraftFollowTestBase(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft(
            name="Iznik Tile", description="A painted tile", how_made="Painted and fired", culture="Ottoman Iznik",
            latitude=Decimal("40.429100"), longitude=Decimal("29.721000"),
        )
        self.craft.materials.set([self.material])
        self.photo = self.make_photo(self.craft, alt_text="A blue and white tile")
        self.follower = User.objects.create_user("zeynep", password="test-pass-123")

    def follow(self, user=None, craft=None):
        self.client.force_login(user or self.follower)
        return self.client.post(reverse("craft_follow", args=[(craft or self.craft).pk]))

    def feed(self, user=None):
        self.client.force_login(user or self.follower)
        response = self.client.get(reverse("feed"))
        self.assertEqual(response.status_code, 200)
        return [(kind, item.pk) for kind, item in response.context["items"]]

    def edit(self, **extra):
        self.client.force_login(self.owner)
        data = self.edit_data([self.photo], **extra)
        response = self.client.post(reverse("craft_edit", args=[self.craft.pk]), data)
        self.assertEqual(response.status_code, 302)
        self.craft.refresh_from_db()


class FollowCraftTests(CraftFollowTestBase):
    def test_following_and_unfollowing(self):
        response = self.follow()
        self.assertRedirects(response, self.craft.get_absolute_url())
        self.assertTrue(CraftFollow.objects.filter(user=self.follower, craft=self.craft).exists())
        self.client.post(reverse("craft_unfollow", args=[self.craft.pk]))
        self.assertFalse(CraftFollow.objects.exists())

    def test_following_twice_keeps_one(self):
        self.follow()
        self.follow()
        self.assertEqual(CraftFollow.objects.count(), 1)
        with transaction.atomic(), self.assertRaises(IntegrityError):
            CraftFollow.objects.create(user=self.follower, craft=self.craft)

    def test_the_owner_cant_follow_their_own_craft(self):
        self.follow(self.owner)
        self.assertFalse(CraftFollow.objects.exists())

    def test_a_hidden_craft_cant_be_followed_by_others(self):
        Craft.objects.filter(pk=self.craft.pk).update(is_hidden=True)
        self.assertEqual(self.follow().status_code, 404)

    def test_visitors_are_sent_to_log_in(self):
        response = self.client.post(reverse("craft_follow", args=[self.craft.pk]))
        self.assertIn(reverse("login"), response.url)
        self.assertContains(self.client.get(self.craft.get_absolute_url()), "Log in to follow")

    def test_the_page_shows_only_the_number_of_followers(self):
        CraftFollow.objects.create(user=self.other, craft=self.craft)
        self.follow()
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, "2 followers")
        self.assertContains(response, "Following")
        self.assertNotContains(response, "mehmet")
        self.client.logout()
        visitor = self.client.get(self.craft.get_absolute_url())
        self.assertContains(visitor, "2 followers")
        self.assertNotContains(visitor, "zeynep")
        self.client.force_login(self.owner)
        own = self.client.get(self.craft.get_absolute_url())
        self.assertContains(own, "2 followers")
        self.assertNotContains(own, f'action="{reverse("craft_follow", args=[self.craft.pk])}"')


class MeaningfulChangeTests(CraftFollowTestBase):
    def test_fixing_a_typo_in_the_name_is_not_a_change(self):
        self.edit(name="Iznik tile")
        self.assertEqual(self.craft.name, "Iznik tile")
        self.assertIsNone(self.craft.changed_at)

    def test_adding_a_photo_is_a_change(self):
        self.edit(**{
            "photos-TOTAL_FORMS": "2",
            "photos-1-image": make_image(),
            "photos-1-alt_text": "The back of the tile",
            "photos-1-caption": "",
        })
        self.assertEqual(self.craft.photos.count(), 2)
        self.assertIsNotNone(self.craft.changed_at)

    def test_a_new_description_is_a_change(self):
        self.edit(description="A tile painted with tulips")
        self.assertIsNotNone(self.craft.changed_at)

    def test_new_materials_are_a_change(self):
        self.edit(new_materials="Quartz")
        self.assertIsNotNone(self.craft.changed_at)

    def test_a_new_part_is_a_change(self):
        self.edit(**{"parts-TOTAL_FORMS": "1", "parts-0-name": "Glaze layer", "parts-0-material_names": "Glaze"})
        self.assertIsNotNone(self.craft.changed_at)

    def test_adding_a_craft_is_not_an_update(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("craft_add"), self.form_data(name="Another tile"))
        self.assertIsNone(Craft.objects.get(name="Another tile").changed_at)


class CraftFeedTests(CraftFollowTestBase):
    def setUp(self):
        super().setUp()
        self.follow()

    def test_a_new_comment_on_a_followed_craft_appears(self):
        comment = Comment.objects.create(craft=self.craft, author=self.other, text="Which brush?")
        self.assertEqual(self.feed(), [("comment", comment.pk)])
        self.assertContains(self.client.get(reverse("feed")), "commented on")

    def test_a_new_story_on_a_followed_craft_appears(self):
        story = CraftStory.objects.create(craft=self.craft, author=self.other, text="My grandmother had one.")
        self.assertEqual(self.feed(), [("story", story.pk)])

    def test_adding_a_photo_shows_updated_and_a_typo_doesnt(self):
        self.edit(name="Iznik tile")
        self.assertEqual(self.feed(), [])
        self.edit(**{
            "name": "Iznik tile",
            "photos-TOTAL_FORMS": "2",
            "photos-1-image": make_image(),
            "photos-1-alt_text": "The back of the tile",
            "photos-1-caption": "",
        })
        self.assertEqual(self.feed(), [("update", self.craft.pk)])
        self.assertContains(self.client.get(reverse("feed")), "A craft you follow was updated")

    def test_a_hidden_craft_drops_out(self):
        Comment.objects.create(craft=self.craft, author=self.other, text="Which brush?")
        Craft.objects.filter(pk=self.craft.pk).update(changed_at=timezone.now())
        self.assertEqual(len(self.feed()), 2)
        Craft.objects.filter(pk=self.craft.pk).update(is_hidden=True)
        self.assertEqual(self.feed(), [])

    def test_hidden_comments_and_own_comments_dont_appear(self):
        Comment.objects.create(craft=self.craft, author=self.other, text="Rude", is_hidden=True)
        Comment.objects.create(craft=self.craft, author=self.follower, text="My own question")
        self.assertEqual(self.feed(), [])

    def test_a_story_by_a_followed_person_on_a_followed_craft_appears_once(self):
        Follow.objects.create(follower=self.follower, followed=self.other)
        story = CraftStory.objects.create(craft=self.craft, author=self.other, text="I saw it made.")
        self.assertEqual(self.feed(), [("story", story.pk)])

    def test_newest_first_across_kinds(self):
        now = timezone.now()
        comment = Comment.objects.create(craft=self.craft, author=self.other, text="Old question")
        Comment.objects.filter(pk=comment.pk).update(created_at=now - timedelta(days=2))
        story = CraftStory.objects.create(craft=self.craft, author=self.other, text="A story")
        CraftStory.objects.filter(pk=story.pk).update(created_at=now - timedelta(days=1))
        Craft.objects.filter(pk=self.craft.pk).update(changed_at=now)
        self.assertEqual(self.feed(), [("update", self.craft.pk), ("story", story.pk), ("comment", comment.pk)])

    def test_the_query_count_does_not_grow(self):
        Comment.objects.create(craft=self.craft, author=self.other, text="First")
        CraftStory.objects.create(craft=self.craft, author=self.other, text="Story")
        Craft.objects.filter(pk=self.craft.pk).update(changed_at=timezone.now())

        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(reverse("feed"))
            return len(context.captured_queries)

        self.client.force_login(self.follower)
        small = count()
        for number in range(4):
            craft = self.make_craft(name=f"Rug {number}", author=self.other)
            CraftFollow.objects.create(user=self.follower, craft=craft)
            Comment.objects.create(craft=craft, author=self.other, text=f"Comment {number}")
            Craft.objects.filter(pk=craft.pk).update(changed_at=timezone.now())
        self.assertEqual(count(), small)
