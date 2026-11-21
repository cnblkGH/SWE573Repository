from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from craft1.models import CraftStory
from craft1.tests import CraftTestBase

from .models import Report


class ReportTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.story = CraftStory.objects.create(
            craft=self.craft, author=self.owner, text="My grandmother wove this pattern."
        )

    def report(self, **extra):
        data = {"reporter": self.other, "reason": Report.Reason.WRONG_INFO}
        data.update(extra)
        return Report.objects.create(**data)


class ReportTargetTests(ReportTestBase):
    def test_report_on_a_craft(self):
        report = self.report(craft=self.craft)
        self.assertEqual(report.target, self.craft)

    def test_report_on_a_story(self):
        report = self.report(story=self.story)
        self.assertEqual(report.target, self.story)

    def test_report_with_both_targets_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.report(craft=self.craft, story=self.story)

    def test_report_with_no_target_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.report()

    def test_no_target_gives_a_form_error(self):
        report = Report(reporter=self.other, reason=Report.Reason.OTHER)
        with self.assertRaises(ValidationError):
            report.full_clean()


class OneOpenReportTests(ReportTestBase):
    def test_second_open_report_on_same_craft_is_rejected(self):
        self.report(craft=self.craft)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.report(craft=self.craft)

    def test_second_open_report_on_same_story_is_rejected(self):
        self.report(story=self.story)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.report(story=self.story)

    def test_reporting_again_after_resolved_is_allowed(self):
        first = self.report(craft=self.craft)
        first.status = Report.Status.RESOLVED
        first.save()
        self.report(craft=self.craft)
        self.assertEqual(self.craft.reports.count(), 2)

    def test_reporting_the_craft_and_its_story_is_allowed(self):
        self.report(craft=self.craft)
        self.report(story=self.story)
        self.assertEqual(Report.objects.count(), 2)

    def test_other_users_can_report_the_same_craft(self):
        self.report(craft=self.craft)
        self.report(craft=self.craft, reporter=self.staff)
        self.assertEqual(self.craft.reports.count(), 2)


class ReportDeletionTests(ReportTestBase):
    def test_deleting_the_reporter_deletes_their_reports(self):
        self.report(craft=self.craft)
        self.other.delete()
        self.assertEqual(Report.objects.count(), 0)

    def test_deleting_a_craft_deletes_reports_on_it_and_on_its_stories(self):
        self.report(craft=self.craft)
        self.report(story=self.story)
        self.craft.delete()
        self.assertEqual(Report.objects.count(), 0)
        self.assertEqual(CraftStory.objects.count(), 0)
