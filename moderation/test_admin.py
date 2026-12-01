from django.contrib.auth.models import User
from django.urls import reverse

from craft1.models import Craft, CraftStory

from .models import Report
from .tests import ReportTestBase

CHANGELIST = "admin:moderation_report_changelist"


class ModerationAdminTestBase(ReportTestBase):
    def setUp(self):
        super().setUp()
        self.boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.third = User.objects.create_user("zeynep", password="test-pass-123")
        self.client.force_login(self.boss)
        self.url = reverse(CHANGELIST)

    def act(self, action, reports, url=None, **extra):
        data = {"action": action, "_selected_action": [str(report.pk) for report in reports]}
        data.update(extra)
        return self.client.post(url or self.url, data)


class ReportListTests(ModerationAdminTestBase):
    def test_non_staff_cant_open_the_admin(self):
        self.client.force_login(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response.url)

    def test_list_shows_the_item_and_its_open_reports(self):
        self.report(craft=self.craft)
        self.report(craft=self.craft, reporter=self.third)
        self.report(story=self.story)
        response = self.client.get(self.url)
        self.assertContains(response, "Craft: Kilim")
        self.assertNotContains(response, reverse("admin:craft1_craft_change", args=[self.craft.pk]))
        counts = {report.pk: report.open_count for report in response.context["cl"].result_list}
        self.assertEqual(sorted(counts.values()), [1, 2, 2])

    def test_open_reports_come_first(self):
        closed = self.report(craft=self.craft, status=Report.Status.DISMISSED)
        open_report = self.report(story=self.story)
        rows = list(self.client.get(self.url).context["cl"].result_list)
        self.assertEqual(rows[0], open_report)
        self.assertEqual(rows[-1], closed)

    def test_reported_item_links_to_the_report(self):
        report = self.report(craft=self.craft)
        response = self.client.get(self.url)
        report_url = reverse("admin:moderation_report_change", args=[report.pk])
        self.assertContains(response, f'<a href="{report_url}">Craft: Kilim</a>', html=True)

    def test_report_page_links_to_the_reported_item(self):
        craft_report = self.report(craft=self.craft)
        story_report = self.report(story=self.story)
        response = self.client.get(reverse("admin:moderation_report_change", args=[craft_report.pk]))
        self.assertContains(response, reverse("admin:craft1_craft_change", args=[self.craft.pk]))
        self.assertContains(response, self.craft.get_absolute_url())
        response = self.client.get(reverse("admin:moderation_report_change", args=[story_report.pk]))
        self.assertContains(response, reverse("admin:craft1_craftstory_change", args=[self.story.pk]))
        self.assertContains(response, f"#story-{self.story.pk}")

    def test_report_content_is_read_only(self):
        report = self.report(craft=self.craft, comment="Wrong date")
        response = self.client.get(reverse("admin:moderation_report_change", args=[report.pk]))
        self.assertContains(response, "Wrong date")
        self.assertNotContains(response, 'name="comment"')
        self.assertNotContains(response, 'name="status"')

    def test_reports_cant_be_added_in_the_admin(self):
        response = self.client.get(reverse("admin:moderation_report_add"))
        self.assertEqual(response.status_code, 403)

    def test_bulk_delete_of_reports_is_not_offered(self):
        self.report(craft=self.craft)
        response = self.client.get(self.url)
        actions = [name for name, _ in response.context["action_form"].fields["action"].choices]
        self.assertIn("hide_items", actions)
        self.assertNotIn("delete_selected", actions)


class HideTests(ModerationAdminTestBase):
    def test_first_step_asks_for_the_reason(self):
        report = self.report(craft=self.craft)
        response = self.act("hide_items", [report])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Reason shown to the owner")
        self.assertContains(response, "Craft: Kilim")
        self.craft.refresh_from_db()
        self.assertFalse(self.craft.is_hidden)

    def test_hiding_resolves_every_open_report_on_the_item(self):
        first = self.report(craft=self.craft)
        second = self.report(craft=self.craft, reporter=self.third)
        on_story = self.report(story=self.story)
        response = self.act("hide_items", [first], apply="Hide", reason="Copied from a website")
        self.assertEqual(response.status_code, 302)
        self.craft.refresh_from_db()
        self.assertTrue(self.craft.is_hidden)
        self.assertEqual(self.craft.hidden_reason, "Copied from a website")
        for report in [first, second]:
            report.refresh_from_db()
            self.assertEqual(report.status, Report.Status.RESOLVED)
            self.assertIsNotNone(report.resolved_at)
        on_story.refresh_from_db()
        self.assertEqual(on_story.status, Report.Status.OPEN)

    def test_reason_is_required(self):
        report = self.report(craft=self.craft)
        response = self.act("hide_items", [report], apply="Hide", reason="")
        self.assertEqual(response.status_code, 200)
        self.craft.refresh_from_db()
        self.assertFalse(self.craft.is_hidden)

    def test_hidden_craft_is_gone_for_others_and_the_owner_sees_why(self):
        report = self.report(craft=self.craft)
        self.act("hide_items", [report], apply="Hide", reason="Copied from a website")
        self.client.logout()
        data = self.client.get(reverse("craft_map_data")).json()
        self.assertNotIn(self.craft.pk, [craft["id"] for craft in data["crafts"]])
        self.assertEqual(self.client.get(self.craft.get_absolute_url()).status_code, 404)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.craft.get_absolute_url()), "Copied from a website")

    def test_hiding_a_story(self):
        report = self.report(story=self.story)
        self.act("hide_items", [report], apply="Hide", reason="Off topic")
        self.story.refresh_from_db()
        self.assertTrue(self.story.is_hidden)
        self.craft.refresh_from_db()
        self.assertFalse(self.craft.is_hidden)


class DismissAndDeleteTests(ModerationAdminTestBase):
    def test_dismiss_closes_all_open_reports_and_changes_nothing(self):
        first = self.report(craft=self.craft)
        second = self.report(craft=self.craft, reporter=self.third)
        self.act("dismiss_reports", [first], index="0")
        for report in [first, second]:
            report.refresh_from_db()
            self.assertEqual(report.status, Report.Status.DISMISSED)
            self.assertIsNotNone(report.resolved_at)
        self.craft.refresh_from_db()
        self.assertFalse(self.craft.is_hidden)

    def test_delete_asks_first(self):
        report = self.report(craft=self.craft)
        response = self.act("delete_items", [report])
        self.assertContains(response, "be undone.")
        self.assertTrue(Craft.objects.filter(pk=self.craft.pk).exists())

    def test_delete_removes_the_craft(self):
        report = self.report(craft=self.craft)
        self.act("delete_items", [report], apply="Delete")
        self.assertFalse(Craft.objects.filter(pk=self.craft.pk).exists())
        self.assertFalse(Report.objects.filter(pk=report.pk).exists())

    def test_delete_a_story_keeps_the_craft(self):
        report = self.report(story=self.story)
        self.act("delete_items", [report], apply="Delete")
        self.assertFalse(CraftStory.objects.filter(pk=self.story.pk).exists())
        self.assertTrue(Craft.objects.filter(pk=self.craft.pk).exists())


class CraftAndStoryAdminTests(ModerationAdminTestBase):
    def test_craft_admin_hide_and_unhide(self):
        report = self.report(craft=self.craft)
        url = reverse("admin:craft1_craft_changelist")
        self.client.post(url, {
            "action": "hide_crafts",
            "_selected_action": [str(self.craft.pk)],
            "apply": "Hide",
            "reason": "Duplicate",
        })
        self.craft.refresh_from_db()
        self.assertTrue(self.craft.is_hidden)
        report.refresh_from_db()
        self.assertEqual(report.status, Report.Status.RESOLVED)
        self.client.post(url, {"action": "unhide_crafts", "_selected_action": [str(self.craft.pk)], "index": "0"})
        self.craft.refresh_from_db()
        self.assertFalse(self.craft.is_hidden)
        self.assertEqual(self.craft.hidden_reason, "")

    def test_story_admin_hide(self):
        url = reverse("admin:craft1_craftstory_changelist")
        self.client.post(url, {
            "action": "hide_stories",
            "_selected_action": [str(self.story.pk)],
            "apply": "Hide",
            "reason": "Off topic",
        })
        self.story.refresh_from_db()
        self.assertTrue(self.story.is_hidden)

    def test_reports_are_shown_on_the_craft_and_story_pages(self):
        self.report(craft=self.craft, comment="Wrong date")
        self.report(story=self.story, comment="Not about this craft")
        craft_page = self.client.get(reverse("admin:craft1_craft_change", args=[self.craft.pk]))
        self.assertContains(craft_page, "Wrong date")
        story_page = self.client.get(reverse("admin:craft1_craftstory_change", args=[self.story.pk]))
        self.assertContains(story_page, "Not about this craft")
