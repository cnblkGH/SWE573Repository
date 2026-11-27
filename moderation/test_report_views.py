from django.contrib.auth.models import User
from django.urls import reverse

from craft1.models import CraftStory

from .models import Report
from .tests import ReportTestBase


class ReportViewTestBase(ReportTestBase):
    def setUp(self):
        super().setUp()
        self.craft_url = reverse("report_craft", args=[self.craft.pk])
        self.story_url = reverse("report_story", args=[self.story.pk])
        self.client.force_login(self.other)

    def send(self, url, reason="wrong_info", comment="The date is wrong."):
        return self.client.post(url, {"reason": reason, "comment": comment})

    def reports_by_other(self):
        return Report.objects.filter(reporter=self.other)


class ReportCraftTests(ReportViewTestBase):
    def test_visitor_is_sent_to_log_in(self):
        self.client.logout()
        for url in [self.craft_url, self.story_url]:
            response = self.client.get(url)
            self.assertRedirects(response, f'{reverse("login")}?next={url}')

    def test_form_page(self):
        response = self.client.get(self.craft_url)
        self.assertContains(response, "Report a craft")
        self.assertContains(response, 'type="radio"')
        self.assertContains(response, "Wrong information")
        self.assertContains(response, 'for="id_comment"')
        self.assertNotContains(response, "---------")

    def test_report_is_saved_as_open(self):
        response = self.send(self.craft_url)
        self.assertRedirects(response, self.craft.get_absolute_url(), fetch_redirect_response=False)
        report = self.reports_by_other().get()
        self.assertEqual(report.craft, self.craft)
        self.assertIsNone(report.story)
        self.assertEqual(report.status, Report.Status.OPEN)
        self.assertEqual(report.reason, Report.Reason.WRONG_INFO)
        self.assertEqual(report.comment, "The date is wrong.")
        page = self.client.get(self.craft.get_absolute_url())
        self.assertContains(page, "Thanks, an admin will check this.")

    def test_comment_is_optional(self):
        self.send(self.craft_url, comment="")
        self.assertEqual(self.reports_by_other().count(), 1)

    def test_reason_is_required(self):
        response = self.client.post(self.craft_url, {"comment": "Hmm"})
        self.assertTrue(response.context["form"].errors.get("reason"))
        self.assertContains(response, 'role="alert"')
        self.assertFalse(self.reports_by_other().exists())

    def test_unknown_reason_is_refused(self):
        response = self.send(self.craft_url, reason="spam")
        self.assertTrue(response.context["form"].errors.get("reason"))
        self.assertFalse(self.reports_by_other().exists())

    def test_comment_too_long(self):
        response = self.send(self.craft_url, comment="x" * 1001)
        self.assertTrue(response.context["form"].errors.get("comment"))
        self.assertFalse(self.reports_by_other().exists())

    def test_own_craft_gives_403(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.craft_url).status_code, 403)
        self.assertEqual(self.send(self.craft_url).status_code, 403)
        self.assertFalse(Report.objects.exists())

    def test_hidden_craft_of_someone_else_is_not_found(self):
        self.craft.is_hidden = True
        self.craft.save()
        self.assertEqual(self.client.get(self.craft_url).status_code, 404)

    def test_second_open_report_is_refused(self):
        self.send(self.craft_url)
        response = self.client.get(self.craft_url)
        self.assertContains(response, "You already reported this craft.")
        self.assertNotContains(response, "Send report")
        response = self.send(self.craft_url, reason="other")
        self.assertContains(response, "You already reported this craft.")
        self.assertEqual(self.reports_by_other().count(), 1)

    def test_reporting_again_after_it_was_closed(self):
        self.send(self.craft_url)
        self.reports_by_other().update(status=Report.Status.DISMISSED)
        self.send(self.craft_url, reason="other")
        self.assertEqual(self.reports_by_other().count(), 2)


class ReportStoryTests(ReportViewTestBase):
    def test_story_report_is_saved(self):
        response = self.send(self.story_url, reason="inappropriate")
        self.assertRedirects(
            response,
            f"{self.craft.get_absolute_url()}#story-{self.story.pk}",
            fetch_redirect_response=False,
        )
        report = self.reports_by_other().get()
        self.assertEqual(report.story, self.story)
        self.assertIsNone(report.craft)

    def test_form_shows_the_story(self):
        response = self.client.get(self.story_url)
        self.assertContains(response, "Report a story")
        self.assertContains(response, "My grandmother wove this pattern.")

    def test_own_story_gives_403(self):
        story = CraftStory.objects.create(craft=self.craft, author=self.other, text="Mine")
        response = self.send(reverse("report_story", args=[story.pk]))
        self.assertEqual(response.status_code, 403)

    def test_hidden_story_is_not_found(self):
        self.story.is_hidden = True
        self.story.save()
        self.assertEqual(self.client.get(self.story_url).status_code, 404)

    def test_story_on_a_hidden_craft_is_not_found(self):
        self.craft.is_hidden = True
        self.craft.save()
        self.assertEqual(self.client.get(self.story_url).status_code, 404)

    def test_second_open_report_is_refused(self):
        self.send(self.story_url)
        response = self.send(self.story_url)
        self.assertContains(response, "You already reported this story.")
        self.assertEqual(self.reports_by_other().count(), 1)

    def test_craft_and_story_reports_are_separate(self):
        self.send(self.craft_url)
        self.send(self.story_url)
        self.assertEqual(self.reports_by_other().count(), 2)


class CraftPageReportLinkTests(ReportViewTestBase):
    def test_other_user_sees_report_links(self):
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, f'href="{self.craft_url}"')
        self.assertContains(response, f'href="{self.story_url}"')

    def test_owner_sees_no_report_links_on_own_content(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.craft.get_absolute_url())
        self.assertNotContains(response, self.craft_url)
        self.assertNotContains(response, self.story_url)

    def test_visitor_sees_no_report_links(self):
        self.client.logout()
        response = self.client.get(self.craft.get_absolute_url())
        self.assertNotContains(response, self.craft_url)
        self.assertNotContains(response, self.story_url)

    def test_owner_can_report_someone_elses_story_on_their_craft(self):
        writer = User.objects.create_user("zeynep", password="test-pass-123")
        story = CraftStory.objects.create(craft=self.craft, author=writer, text="Not true at all")
        self.client.force_login(self.owner)
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, reverse("report_story", args=[story.pk]))
