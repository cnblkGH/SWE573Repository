from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from moderation import services
from moderation.models import Report

from .models import Activity, Comment, CraftStory
from .tests import CraftTestBase


class ActivityTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.owner.first_name, self.owner.last_name = "Aylin", "Demir"
        self.owner.save()
        self.craft = self.make_craft()
        self.boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.profile_url = reverse("profile", args=[self.owner.username])

    def texts(self, user=None):
        return list((user or self.owner).activities.values_list("text", flat=True))


class HiddenEventTests(ActivityTestBase):
    def test_hiding_a_craft_in_the_admin_creates_an_event_with_the_reason(self):
        self.client.force_login(self.boss)
        self.client.post(reverse("admin:craft1_craft_changelist"), {
            "action": "hide_crafts", "_selected_action": [str(self.craft.pk)], "apply": "Hide", "reason": "Copied photos",
        })
        event = Activity.objects.get(user=self.owner)
        self.assertEqual(event.kind, Activity.Kind.HIDDEN)
        self.assertEqual(event.text, 'An admin hid your craft "Kilim".')
        self.assertEqual(event.reason, "Copied photos")
        self.assertEqual(event.link, self.craft.get_absolute_url())

    def test_hiding_from_a_report_and_showing_again(self):
        report = Report.objects.create(craft=self.craft, reporter=self.other, reason=Report.Reason.OTHER)
        self.client.force_login(self.boss)
        self.client.post(reverse("admin:moderation_report_changelist"), {
            "action": "hide_items", "_selected_action": [str(report.pk)], "apply": "Hide", "reason": "Wrong place",
        })
        self.client.post(reverse("admin:craft1_craft_changelist"), {
            "action": "unhide_crafts", "_selected_action": [str(self.craft.pk)],
        })
        self.assertEqual(self.texts(), ['An admin showed your craft "Kilim" again.', 'An admin hid your craft "Kilim".'])

    def test_showing_something_that_wasnt_hidden_creates_nothing(self):
        services.unhide(self.craft)
        self.assertFalse(Activity.objects.exists())

    def test_stories_and_comments_too(self):
        story = CraftStory.objects.create(craft=self.craft, author=self.other, text="A story")
        comment = Comment.objects.create(craft=self.craft, author=self.other, text="A comment")
        services.hide(story, "Off topic")
        services.hide(comment, "Rude")
        events = list(self.other.activities.order_by("id"))
        self.assertEqual(events[0].text, 'An admin hid your story about "Kilim".')
        self.assertEqual(events[0].link, f"{self.craft.get_absolute_url()}#story-{story.pk}")
        self.assertEqual(events[1].text, 'An admin hid your comment on "Kilim".')
        self.assertEqual(events[1].reason, "Rude")

    def test_staff_hiding_their_own_craft_get_no_event(self):
        own = self.make_craft(name="Staff rug", author=self.staff)
        services.hide(own, "Test", actor=self.staff)
        self.assertFalse(Activity.objects.exists())


class SocialEventTests(ActivityTestBase):
    def setUp(self):
        super().setUp()
        self.other.first_name = "Mehmet"
        self.other.save()
        self.client.force_login(self.other)

    def test_a_comment_appreciation_and_follows(self):
        self.client.post(reverse("comment_add", args=[self.craft.pk]), {"text": "Which loom was used?"})
        self.client.post(reverse("appreciate", args=[self.craft.pk]))
        self.client.post(reverse("craft_follow", args=[self.craft.pk]))
        self.client.post(reverse("follow", args=[self.owner.username]))
        self.assertEqual(self.texts(), [
            "Mehmet started following you.",
            'Mehmet started following "Kilim".',
            'Mehmet appreciated "Kilim".',
            'Mehmet commented on "Kilim": "Which loom was used?"',
        ])
        follow = self.owner.activities.get(kind=Activity.Kind.FOLLOW)
        self.assertEqual(follow.link, reverse("profile", args=[self.other.username]))

    def test_doing_it_twice_creates_one_event(self):
        for _ in range(2):
            self.client.post(reverse("appreciate", args=[self.craft.pk]))
            self.client.post(reverse("follow", args=[self.owner.username]))
        self.assertEqual(self.owner.activities.count(), 2)

    def test_no_event_for_your_own_actions_on_your_own_content(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("comment_add", args=[self.craft.pk]), {"text": "My own note"})
        self.client.post(reverse("appreciate", args=[self.craft.pk]))
        self.client.post(reverse("craft_follow", args=[self.craft.pk]))
        self.client.post(reverse("follow", args=[self.owner.username]))
        self.assertFalse(Activity.objects.exists())

    def test_a_long_comment_is_shortened(self):
        self.client.post(reverse("comment_add", args=[self.craft.pk]), {"text": "x" * 500})
        text = self.texts()[0]
        self.assertLessEqual(len(text), Activity.MAX_TEXT)
        self.assertIn("…", text)


class ActivityListTests(ActivityTestBase):
    def setUp(self):
        super().setUp()
        services.hide(self.craft, "Copied photos")
        Activity.objects.create(user=self.owner, kind=Activity.Kind.FOLLOW, text="Mehmet started following you.", link="/")

    def test_the_owner_sees_the_events_with_the_reason_newest_first(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.profile_url)
        items = list(response.context["activities"].object_list)
        self.assertEqual([item.text for item in items], ["Mehmet started following you.", 'An admin hid your craft "Kilim".'])
        self.assertTrue(all(item.is_new for item in items))
        self.assertContains(response, "Reason: Copied photos")
        self.assertContains(response, "New</span>")

    def test_opening_it_marks_the_events_read(self):
        self.client.force_login(self.owner)
        home = self.client.get(reverse("home"))
        self.assertContains(home, "Activity (2 new)")
        self.client.get(self.profile_url)
        self.assertFalse(self.owner.activities.filter(read=False).exists())
        again = self.client.get(self.profile_url)
        self.assertFalse(any(item.is_new for item in again.context["activities"].object_list))
        self.assertNotContains(again, "new)")

    def test_only_the_owner_sees_their_activity(self):
        for user in [None, self.other, self.staff]:
            with self.subTest(user=user):
                if user:
                    self.client.force_login(user)
                response = self.client.get(self.profile_url)
                self.assertIsNone(response.context["activities"])
                self.assertNotContains(response, 'id="activity"')
        self.assertTrue(self.owner.activities.filter(read=False).exists())

    def test_events_go_with_the_account(self):
        self.owner.delete()
        self.assertFalse(Activity.objects.exists())

    def test_the_query_count_does_not_grow(self):
        self.client.force_login(self.owner)

        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(self.profile_url)
            return len(context.captured_queries)

        small = count()
        for number in range(5):
            Activity.objects.create(user=self.owner, kind=Activity.Kind.APPRECIATION, text=f"Event {number}", link="/")
        self.assertEqual(count(), small)
