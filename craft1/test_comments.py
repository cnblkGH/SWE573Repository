from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from moderation.models import Report

from .models import Comment, Craft, CraftStory
from .tests import CraftTestBase


class CommentTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.add_url = reverse("comment_add", args=[self.craft.pk])

    def comment(self, text="Which loom was used?", author=None, **extra):
        return Comment.objects.create(craft=self.craft, author=author or self.other, text=text, **extra)


class AddCommentTests(CommentTestBase):
    def test_a_comment_appears_with_the_author_and_date(self):
        self.client.force_login(self.other)
        response = self.client.post(self.add_url, {"text": "Which loom was used?"})
        comment = Comment.objects.get()
        self.assertRedirects(response, f"{self.craft.get_absolute_url()}#comment-{comment.pk}")
        page = self.client.get(self.craft.get_absolute_url())
        self.assertContains(page, "Which loom was used?")
        self.assertContains(page, f'<a href="{reverse("profile", args=["mehmet"])}">mehmet</a>', html=True)
        self.assertContains(page, comment.created_at.strftime("%Y"))
        self.assertContains(page, "Comments (1)")

    def test_empty_and_too_long_comments_are_refused_and_the_text_kept(self):
        self.client.force_login(self.other)
        response = self.client.post(self.add_url, {"text": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["comment_form"].errors["text"])
        long_text = "x" * 1001
        response = self.client.post(self.add_url, {"text": long_text})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["comment_form"].errors["text"])
        self.assertContains(response, long_text)
        self.assertFalse(Comment.objects.exists())

    def test_visitors_are_sent_to_log_in(self):
        response = self.client.post(self.add_url, {"text": "Hello"})
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(Comment.objects.exists())
        self.assertContains(self.client.get(self.craft.get_absolute_url()), "Log in to comment")

    def test_a_hidden_craft_cant_be_commented_by_others(self):
        Craft.objects.filter(pk=self.craft.pk).update(is_hidden=True)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.add_url, {"text": "Hello"}).status_code, 404)

    def test_only_post_is_accepted(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.add_url).status_code, 405)


class DeleteCommentTests(CommentTestBase):
    def test_the_author_can_delete_their_comment(self):
        comment = self.comment()
        self.client.force_login(self.other)
        url = reverse("comment_delete", args=[comment.pk])
        self.assertContains(self.client.get(url), "Delete your comment?")
        response = self.client.post(url)
        self.assertRedirects(response, f"{self.craft.get_absolute_url()}#comments")
        self.assertFalse(Comment.objects.exists())

    def test_others_cant_delete_it(self):
        comment = self.comment()
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(reverse("comment_delete", args=[comment.pk])).status_code, 404)
        self.assertTrue(Comment.objects.exists())

    def test_comments_go_with_the_craft_and_the_account(self):
        self.comment()
        self.comment(author=self.staff)
        self.other.delete()
        self.assertEqual(Comment.objects.count(), 1)
        self.craft.delete()
        self.assertFalse(Comment.objects.exists())


class HiddenCommentTests(CommentTestBase):
    def setUp(self):
        super().setUp()
        self.hidden = self.comment(text="Rude words here", is_hidden=True, hidden_reason="Insulting")

    def page(self, user=None):
        if user:
            self.client.force_login(user)
        return self.client.get(self.craft.get_absolute_url())

    def test_the_author_sees_it_with_the_reason(self):
        response = self.page(self.other)
        self.assertContains(response, "Rude words here")
        self.assertContains(response, "Reason: Insulting")

    def test_others_dont_see_it(self):
        self.assertNotContains(self.page(), "Rude words here")
        self.assertNotContains(self.page(self.owner), "Rude words here")

    def test_staff_see_it(self):
        self.assertContains(self.page(self.staff), "Reason: Insulting")


class CommentReportTests(CommentTestBase):
    def setUp(self):
        super().setUp()
        self.target = self.comment()
        self.url = reverse("report_comment", args=[self.target.pk])

    def test_reporting_a_comment(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.url), "Report a comment")
        response = self.client.post(self.url, {"reason": Report.Reason.INAPPROPRIATE, "comment": "Rude"})
        self.assertRedirects(response, f"{self.craft.get_absolute_url()}#comment-{self.target.pk}")
        report = Report.objects.get()
        self.assertEqual(report.target, self.target)

    def test_one_open_report_per_user(self):
        self.client.force_login(self.owner)
        self.client.post(self.url, {"reason": Report.Reason.OTHER})
        response = self.client.post(self.url, {"reason": Report.Reason.OTHER})
        self.assertContains(response, "You already reported this comment.")
        self.assertEqual(Report.objects.count(), 1)

    def test_the_author_cant_report_their_own_comment(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_a_report_has_exactly_one_target(self):
        story = CraftStory.objects.create(craft=self.craft, author=self.other, text="A story")
        for targets in [{"craft": self.craft, "craft_comment": self.target}, {"story": story, "craft_comment": self.target}]:
            with self.subTest(targets=list(targets)):
                with transaction.atomic(), self.assertRaises(IntegrityError):
                    Report.objects.create(reporter=self.owner, reason=Report.Reason.OTHER, **targets)
        report = Report(reporter=self.owner, reason=Report.Reason.OTHER, craft=self.craft, craft_comment=self.target)
        with self.assertRaises(ValidationError):
            report.clean()

    def test_hiding_from_the_report_list(self):
        report = Report.objects.create(reporter=self.owner, reason=Report.Reason.INAPPROPRIATE, craft_comment=self.target)
        boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(boss)
        url = reverse("admin:moderation_report_changelist")
        listing = self.client.get(url)
        self.assertContains(listing, f"Comment: {self.target}")
        response = self.client.post(url, {
            "action": "hide_items", "_selected_action": [str(report.pk)], "apply": "Hide", "reason": "Off topic",
        })
        self.assertEqual(response.status_code, 302)
        self.target.refresh_from_db()
        report.refresh_from_db()
        self.assertEqual((self.target.is_hidden, self.target.hidden_reason), (True, "Off topic"))
        self.assertEqual(report.status, Report.Status.RESOLVED)
        change = self.client.get(reverse("admin:moderation_report_change", args=[report.pk]))
        self.assertContains(change, reverse("admin:craft1_comment_change", args=[self.target.pk]))
        self.assertContains(change, f"#comment-{self.target.pk}")

    def test_comment_admin_hides_and_shows_again(self):
        boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(boss)
        url = reverse("admin:craft1_comment_changelist")
        data = {"action": "hide_comments", "_selected_action": [str(self.target.pk)], "apply": "Hide", "reason": "Spam"}
        self.client.post(url, data)
        self.target.refresh_from_db()
        self.assertTrue(self.target.is_hidden)
        self.client.post(url, {"action": "unhide_comments", "_selected_action": [str(self.target.pk)]})
        self.target.refresh_from_db()
        self.assertEqual((self.target.is_hidden, self.target.hidden_reason), (False, ""))

    def test_deleting_the_comment_deletes_its_reports(self):
        Report.objects.create(reporter=self.owner, reason=Report.Reason.OTHER, craft_comment=self.target)
        self.target.delete()
        self.assertFalse(Report.objects.exists())


class CommentQueryCountTests(CommentTestBase):
    def test_the_query_count_does_not_grow_with_comments(self):
        self.comment()

        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(self.craft.get_absolute_url())
            return len(context.captured_queries)

        small = count()
        for number in range(5):
            user = User.objects.create_user(f"user{number}", password="test-pass-123")
            self.comment(text=f"Comment {number}", author=user)
        self.assertEqual(count(), small)
