from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import CraftStory, Material
from .tests import CraftTestBase


class ProfileTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.owner.first_name, self.owner.last_name = "Aylin", "Demir"
        self.owner.save()
        wool = Material.objects.create(name="Wool")
        self.kilim = self.make_craft(name="Anatolian kilim")
        self.kilim.materials.set([wool])
        self.hidden_craft = self.make_craft(name="Hidden rug", is_hidden=True, hidden_reason="Copied photos")
        self.others_craft = self.make_craft(name="Felt panel", author=self.other)
        self.others_hidden = self.make_craft(name="Secret mask", author=self.other, is_hidden=True)
        self.story = CraftStory.objects.create(craft=self.others_craft, author=self.owner, text="My aunt made these.")
        self.hidden_story = CraftStory.objects.create(
            craft=self.kilim, author=self.owner, text="A rude story.", is_hidden=True, hidden_reason="Rude words"
        )
        self.story_on_hidden = CraftStory.objects.create(
            craft=self.others_hidden, author=self.owner, text="About the secret mask."
        )
        self.url = reverse("profile", args=[self.owner.username])

    def page(self, user=None, **params):
        if user:
            self.client.force_login(user)
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return response

    def names(self, response):
        crafts = [craft.name for craft in response.context["crafts"].object_list]
        stories = [story.text for story in response.context["stories"].object_list]
        return crafts, stories


class ProfilePageTests(ProfileTestBase):
    def test_a_visitor_sees_only_visible_crafts_and_stories(self):
        response = self.page()
        crafts, stories = self.names(response)
        self.assertEqual(crafts, ["Anatolian kilim"])
        self.assertEqual(stories, ["My aunt made these."])
        self.assertContains(response, "Aylin Demir")
        self.assertNotContains(response, "Hidden rug")
        self.assertNotContains(response, "Secret mask")
        self.assertNotContains(response, reverse("craft_edit", args=[self.kilim.pk]))

    def test_the_owner_also_sees_hidden_items_with_the_reason(self):
        response = self.page(self.owner)
        crafts, stories = self.names(response)
        self.assertEqual(sorted(crafts), ["Anatolian kilim", "Hidden rug"])
        self.assertEqual(sorted(stories), ["A rude story.", "My aunt made these."])
        self.assertContains(response, "Reason: Copied photos")
        self.assertContains(response, "Reason: Rude words")
        self.assertContains(response, reverse("craft_edit", args=[self.hidden_craft.pk]))
        self.assertContains(response, reverse("story_edit", args=[self.kilim.pk]))

    def test_another_user_doesnt_see_the_hidden_items(self):
        third = User.objects.create_user("zeynep", password="test-pass-123")
        crafts, stories = self.names(self.page(third))
        self.assertEqual(crafts, ["Anatolian kilim"])
        self.assertEqual(stories, ["My aunt made these."])

    def test_staff_see_the_hidden_items(self):
        crafts, stories = self.names(self.page(self.staff))
        self.assertEqual(sorted(crafts), ["Anatolian kilim", "Hidden rug"])
        self.assertEqual(len(stories), 3)

    def test_an_unknown_username_gives_404(self):
        response = self.client.get(reverse("profile", args=["nobody"]))
        self.assertEqual(response.status_code, 404)

    def test_an_inactive_user_gives_404(self):
        User.objects.filter(pk=self.owner.pk).update(is_active=False)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_crafts_are_paginated_and_keep_the_story_page(self):
        for number in range(12):
            self.make_craft(name=f"Rug {number}")
        response = self.page(stories_page="1")
        self.assertEqual(len(response.context["crafts"].object_list), 12)
        self.assertContains(response, "?stories_page=1&page=2")
        second = self.page(page="2")
        self.assertEqual(len(second.context["crafts"].object_list), 1)

    def test_the_query_count_does_not_grow(self):
        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(self.url)
            return len(context.captured_queries)

        small = count()
        for number in range(4):
            craft = self.make_craft(name=f"Rug {number}", author=self.other)
            CraftStory.objects.create(craft=craft, author=self.owner, text=f"Story {number}")
            self.make_craft(name=f"Bag {number}")
        self.assertEqual(count(), small)


class ProfileLinkTests(ProfileTestBase):
    def test_craft_and_story_authors_link_to_their_profile(self):
        response = self.client.get(self.others_craft.get_absolute_url())
        self.assertContains(response, f'<a href="{self.url}">Aylin Demir</a>', html=True)
        other_url = reverse("profile", args=[self.other.username])
        self.assertContains(response, f'<a href="{other_url}">mehmet</a>', html=True)

    def test_a_deleted_user_is_shown_without_a_link(self):
        self.owner.delete()
        response = self.client.get(self.kilim.get_absolute_url())
        self.assertContains(response, "deleted user")
        self.assertNotContains(response, self.url)

    def test_my_profile_is_in_the_account_menu(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'<a class="dropdown-item" href="{self.url}">My profile</a>', html=True)


class PeopleSearchTests(ProfileTestBase):
    def people(self, query, user=None):
        if user:
            self.client.force_login(user)
        response = self.client.get(reverse("craft_list"), {"q": query, "tab": "people"})
        self.assertEqual(response.status_code, 200)
        return [person.username for person in response.context["page_obj"].object_list]

    def test_searching_a_name_finds_the_person(self):
        self.assertEqual(self.people("Aylin"), ["ayse"])
        self.assertEqual(self.people("aylin demir"), ["ayse"])
        self.assertEqual(self.people("mehm"), ["mehmet"])

    def test_accents_are_ignored(self):
        self.other.first_name, self.other.last_name = "Lucía", "Yıldız"
        self.other.save()
        self.assertEqual(self.people("lucia"), ["mehmet"])
        self.assertEqual(self.people("yildiz"), ["mehmet"])

    def test_only_people_with_something_visible_are_found(self):
        User.objects.create_user("aylinfan", password="test-pass-123")
        quiet = User.objects.create_user("aylin2", password="test-pass-123")
        self.make_craft(name="Quiet rug", author=quiet, is_hidden=True)
        self.assertEqual(self.people("aylin"), ["ayse"])
        self.assertEqual(sorted(self.people("aylin", user=quiet)), ["aylin2", "ayse"])

    def test_the_tabs_show_both_counts(self):
        response = self.client.get(reverse("craft_list"), {"q": "aylin"})
        self.assertEqual(response.context["tab"], "crafts")
        self.assertContains(response, "Crafts (1)")
        self.assertContains(response, "People (1)")
        self.assertContains(response, "?q=aylin&amp;tab=people")
        people = self.client.get(reverse("craft_list"), {"q": "aylin", "tab": "people"})
        self.assertContains(people, "Crafts (1)")
        self.assertContains(people, f'href="{self.url}"')

    def test_the_header_search_mentions_people(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'placeholder="Search crafts and people"')

    def test_no_tabs_without_a_search(self):
        response = self.client.get(reverse("craft_list"), {"tab": "people"})
        self.assertEqual(response.context["tab"], "crafts")
        self.assertNotContains(response, "People (")
