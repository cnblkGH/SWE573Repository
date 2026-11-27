from django.urls import reverse

from moderation.models import Report

from .models import CraftStory
from .tests import CraftTestBase


class StoryTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.url = reverse("story_edit", args=[self.craft.pk])
        self.delete_url = reverse("story_delete", args=[self.craft.pk])
        self.client.force_login(self.other)

    def write(self, text="My grandmother wove this pattern."):
        return self.client.post(self.url, {"text": text})

    def story_of(self, user):
        return CraftStory.objects.filter(craft=self.craft, author=user).first()


class WriteStoryTests(StoryTestBase):
    def test_visitor_is_sent_to_log_in(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.url}')

    def test_empty_form_for_a_new_story(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Write a story")
        self.assertContains(response, 'for="id_text"')
        self.assertContains(response, 'maxlength="3000"')
        self.assertContains(response, 'id="story-counter"')
        self.assertContains(response, 'aria-live="polite"')
        self.assertIsNone(response.context["story"])

    def test_story_is_saved_and_shown_on_the_craft_page(self):
        response = self.write()
        story = self.story_of(self.other)
        self.assertRedirects(
            response, f"{self.craft.get_absolute_url()}#story-{story.pk}", fetch_redirect_response=False
        )
        page = self.client.get(self.craft.get_absolute_url())
        self.assertContains(page, "My grandmother wove this pattern.")
        self.assertContains(page, "mehmet")
        self.assertContains(page, "Your story has been saved.")

    def test_second_visit_edits_the_same_story(self):
        self.write()
        response = self.client.get(self.url)
        self.assertContains(response, "Edit your story")
        self.assertContains(response, "My grandmother wove this pattern.")
        self.write("She learned it from her mother.")
        self.assertEqual(CraftStory.objects.filter(craft=self.craft, author=self.other).count(), 1)
        self.assertEqual(self.story_of(self.other).text, "She learned it from her mother.")

    def test_empty_or_only_spaces_is_refused(self):
        for text in ["", "   \r\n  "]:
            response = self.write(text)
            self.assertTrue(response.context["form"].errors.get("text"))
        self.assertIsNone(self.story_of(self.other))

    def test_too_long_is_refused(self):
        response = self.write("a" * 3001)
        self.assertTrue(response.context["form"].errors.get("text"))
        self.assertIsNone(self.story_of(self.other))

    def test_exactly_the_limit_is_fine(self):
        self.write("a" * 3000)
        self.assertEqual(len(self.story_of(self.other).text), 3000)

    def test_line_breaks_count_as_one_character(self):
        self.write("a" * 1500 + "\r\n" + "a" * 1499)
        story = self.story_of(self.other)
        self.assertIsNotNone(story)
        self.assertNotIn("\r", story.text)

    def test_html_is_shown_as_text_and_line_breaks_are_kept(self):
        self.write("<b>bold</b>\r\nline two")
        page = self.client.get(self.craft.get_absolute_url())
        self.assertContains(page, "&lt;b&gt;bold&lt;/b&gt;<br>line two")

    def test_other_users_story_is_not_touched(self):
        owner_story = CraftStory.objects.create(craft=self.craft, author=self.owner, text="Story by the owner")
        response = self.client.get(self.url)
        self.assertNotContains(response, "Story by the owner")
        self.write("Mine")
        owner_story.refresh_from_db()
        self.assertEqual(owner_story.text, "Story by the owner")
        self.assertEqual(self.story_of(self.other).text, "Mine")

    def test_hidden_craft_of_someone_else_is_not_found(self):
        self.craft.is_hidden = True
        self.craft.save()
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.write().status_code, 404)
        self.assertIsNone(self.story_of(self.other))

    def test_hidden_story_stays_hidden_after_editing(self):
        CraftStory.objects.create(
            craft=self.craft, author=self.other, text="Old", is_hidden=True, hidden_reason="Off topic"
        )
        response = self.client.get(self.url)
        self.assertContains(response, "Hidden by admin.")
        self.assertContains(response, "Off topic")
        self.write("New")
        story = self.story_of(self.other)
        self.assertEqual(story.text, "New")
        self.assertTrue(story.is_hidden)

    def test_errors_are_listed_in_the_summary(self):
        response = self.write("")
        self.assertContains(response, 'role="alert"')
        self.assertContains(response, 'href="#id_text"')


class DeleteStoryTests(StoryTestBase):
    def setUp(self):
        super().setUp()
        self.story = CraftStory.objects.create(craft=self.craft, author=self.other, text="My story")

    def test_get_asks_and_deletes_nothing(self):
        response = self.client.get(self.delete_url)
        self.assertContains(response, "Delete your story?")
        self.assertTrue(CraftStory.objects.filter(pk=self.story.pk).exists())

    def test_post_deletes_the_story_and_its_reports(self):
        report = Report.objects.create(reporter=self.owner, story=self.story, reason=Report.Reason.OTHER)
        response = self.client.post(self.delete_url)
        self.assertRedirects(
            response, f"{self.craft.get_absolute_url()}#stories", fetch_redirect_response=False
        )
        self.assertFalse(CraftStory.objects.filter(pk=self.story.pk).exists())
        self.assertFalse(Report.objects.filter(pk=report.pk).exists())

    def test_user_without_a_story_gets_404(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.delete_url).status_code, 404)
        self.assertTrue(CraftStory.objects.filter(pk=self.story.pk).exists())

    def test_visitor_is_sent_to_log_in(self):
        self.client.logout()
        response = self.client.post(self.delete_url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.delete_url}')
        self.assertTrue(CraftStory.objects.filter(pk=self.story.pk).exists())


class CraftPageStoryLinkTests(StoryTestBase):
    def test_visitor_sees_log_in_to_write(self):
        self.client.logout()
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, f'href="{reverse("login")}?next={self.url}"')
        self.assertContains(response, "Log in to write a story")

    def test_user_without_a_story_sees_write(self):
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, "Write a story")
        self.assertNotContains(response, self.delete_url)

    def test_author_sees_edit_and_delete_on_their_story(self):
        story = CraftStory.objects.create(craft=self.craft, author=self.other, text="My story")
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, "Edit your story")
        self.assertContains(response, f'id="story-{story.pk}"')
        self.assertContains(response, f'href="{self.delete_url}"')

    def test_others_see_no_edit_links_on_a_story(self):
        CraftStory.objects.create(craft=self.craft, author=self.owner, text="Story by the owner")
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, "Story by the owner")
        self.assertContains(response, "Write a story")
        self.assertNotContains(response, self.delete_url)
