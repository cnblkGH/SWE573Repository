from django.contrib.admin.templatetags.admin_list import result_headers
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.test import Client
from django.urls import reverse

from craft1.models import CraftStory
from craft1.tests import CraftTestBase

from . import bans
from .models import ModeratorMessage, Profile

PASSWORD = "test-pass-123"


class BanTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.boss = User.objects.create_superuser("boss", password=PASSWORD)
        self.client.force_login(self.boss)
        self.url = reverse("admin:auth_user_changelist")

    def ban(self, users, reason="Repeated spam"):
        return self.client.post(self.url, {
            "action": "ban_users",
            "_selected_action": [str(user.pk) for user in users],
            "apply": "Ban",
            "reason": reason,
        })

    def log_in(self, password=PASSWORD, username="mehmet"):
        return Client().post(reverse("login"), {"username": username, "password": password})

    def messages(self, response):
        return [str(message) for message in get_messages(response.wsgi_request)]


class BanActionTests(BanTestBase):
    def test_the_first_step_asks_for_the_reason_and_changes_nothing(self):
        response = self.client.post(self.url, {"action": "ban_users", "_selected_action": [str(self.other.pk)]})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Reason shown to the user")
        self.assertIsNone(bans.active_ban(self.other))

    def test_banning_records_the_reason_and_who(self):
        response = self.ban([self.other])
        self.assertEqual(response.status_code, 302)
        profile = Profile.objects.get(user=self.other)
        self.assertEqual((profile.banned, profile.ban_reason, profile.banned_by), (True, "Repeated spam", self.boss))
        self.assertIsNotNone(profile.banned_at)
        self.assertIn("1 banned and logged out. Their crafts and stories stay.", self.messages(response))
        listing = self.client.get(self.url, {"banned": "yes"})
        self.assertEqual([user.username for user in listing.context["cl"].result_list], ["mehmet"])

    def test_a_logged_in_user_is_logged_out(self):
        theirs = Client()
        theirs.force_login(self.other)
        self.assertTrue(theirs.get(reverse("home")).context["user"].is_authenticated)
        self.ban([self.other])
        self.assertFalse(theirs.get(reverse("home")).context["user"].is_authenticated)
        self.assertTrue(self.client.get(reverse("home")).context["user"].is_authenticated)

    def test_the_suspended_columns_can_be_sorted(self):
        self.ban([self.other])
        listing = self.client.get(self.url)
        headers = {header["text"]: header for header in result_headers(listing.context["cl"])}
        self.assertTrue(headers["Suspended"]["sortable"])
        index = list(listing.context["cl"].list_display).index("is_banned")
        users = self.client.get(self.url, {"o": f"-{index}"}).context["cl"].result_list
        self.assertEqual(users[0], self.other)
        ModeratorMessage.objects.create(user=self.other, text="Please check again.")
        messages_url = reverse("admin:accounts_moderatormessage_changelist")
        listing = self.client.get(messages_url)
        headers = {header["text"]: header for header in result_headers(listing.context["cl"])}
        self.assertTrue(headers["Still suspended"]["sortable"])

    def test_the_suspended_filters(self):
        self.ban([self.other])
        suspended = self.client.get(self.url, {"banned": "yes"}).context["cl"].result_list
        self.assertEqual([user.username for user in suspended], ["mehmet"])
        others = self.client.get(self.url, {"banned": "no"}).context["cl"].result_list
        self.assertNotIn(self.other, list(others))
        self.assertIn(self.owner, list(others))
        ModeratorMessage.objects.create(user=self.other, text="Please check again.")
        ModeratorMessage.objects.create(user=self.owner, text="An old message.")
        messages_url = reverse("admin:accounts_moderatormessage_changelist")
        still = self.client.get(messages_url, {"banned": "yes"}).context["cl"].result_list
        self.assertEqual([message.text for message in still], ["Please check again."])
        lifted = self.client.get(messages_url, {"banned": "no"}).context["cl"].result_list
        self.assertEqual([message.text for message in lifted], ["An old message."])

    def test_staff_and_yourself_cant_be_banned(self):
        response = self.ban([self.staff, self.boss, self.other])
        self.assertIn("2 skipped: staff users and your own account can't be banned.", self.messages(response))
        self.assertIsNone(bans.active_ban(self.staff))
        self.assertIsNone(bans.active_ban(self.boss))
        self.assertIsNotNone(bans.active_ban(self.other))
        response = self.ban([self.staff])
        self.assertIn("Staff users and your own account can't be banned.", self.messages(response))

    def test_their_crafts_and_stories_stay(self):
        craft = self.make_craft(name="Felt panel", author=self.other)
        CraftStory.objects.create(craft=craft, author=self.other, text="My grandmother made these.")
        self.ban([self.other])
        visitor = Client()
        page = visitor.get(craft.get_absolute_url())
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "My grandmother made these.")


class SuspendedLoginTests(BanTestBase):
    def setUp(self):
        super().setUp()
        self.ban([self.other], reason="Posting copied photos")

    def test_the_right_password_leads_to_the_suspended_page(self):
        response = self.log_in()
        self.assertRedirects(response, reverse("account_suspended"))
        client = response.wsgi_request
        self.assertFalse(client.user.is_authenticated)

    def test_the_suspended_page_shows_the_reason_and_the_form(self):
        visitor = Client()
        visitor.post(reverse("login"), {"username": "mehmet", "password": PASSWORD})
        page = visitor.get(reverse("account_suspended"))
        self.assertContains(page, "Account suspended")
        self.assertContains(page, "Posting copied photos")
        self.assertContains(page, "Send to the moderators")
        self.assertFalse(page.context["user"].is_authenticated)

    def test_a_wrong_password_shows_the_normal_error(self):
        response = self.log_in(password="wrong-password")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertNotContains(response, "Posting copied photos")

    def test_writing_to_the_moderators(self):
        visitor = Client()
        visitor.post(reverse("login"), {"username": "mehmet", "password": PASSWORD})
        response = visitor.post(reverse("account_suspended"), {"text": "The photos are my own."})
        self.assertRedirects(response, reverse("account_suspended"))
        message = ModeratorMessage.objects.get()
        self.assertEqual((message.user, message.text, message.handled), (self.other, "The photos are my own.", False))
        empty = visitor.post(reverse("account_suspended"), {"text": "  "})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(ModeratorMessage.objects.count(), 1)
        listing = self.client.get(reverse("admin:accounts_moderatormessage_changelist"))
        self.assertContains(listing, "The photos are my own.")

    def test_the_number_of_open_messages_is_limited(self):
        visitor = Client()
        visitor.post(reverse("login"), {"username": "mehmet", "password": PASSWORD})
        for number in range(4):
            visitor.post(reverse("account_suspended"), {"text": f"Message {number}"})
        self.assertEqual(ModeratorMessage.objects.count(), 3)

    def test_logging_in_as_someone_else_closes_the_page(self):
        browser = Client()
        browser.post(reverse("login"), {"username": "mehmet", "password": PASSWORD})
        browser.post(reverse("account_suspended"), {"text": "The photos are my own."})
        browser.post(reverse("login"), {"username": "boss", "password": PASSWORD})
        self.assertRedirects(browser.get(reverse("account_suspended")), reverse("home"))
        self.assertNotIn(bans.SESSION_KEY, browser.session)
        browser.post(reverse("account_suspended"), {"text": "A second message"})
        self.assertEqual(ModeratorMessage.objects.count(), 1)
        browser.post(reverse("logout"))
        self.assertRedirects(browser.get(reverse("account_suspended")), reverse("login"))

    def test_lifting_the_ban_from_the_messages(self):
        browser = Client()
        browser.post(reverse("login"), {"username": "mehmet", "password": PASSWORD})
        browser.post(reverse("account_suspended"), {"text": "The photos are my own."})
        browser.post(reverse("account_suspended"), {"text": "Please check again."})
        message = ModeratorMessage.objects.first()
        url = reverse("admin:accounts_moderatormessage_changelist")
        listing = self.client.get(url)
        self.assertContains(listing, reverse("admin:auth_user_change", args=[self.other.pk]))
        page = self.client.get(reverse("admin:accounts_moderatormessage_change", args=[message.pk]))
        self.assertContains(page, "Posting copied photos")
        response = self.client.post(url, {"action": "lift_bans", "_selected_action": [str(message.pk)]})
        self.assertIn("Ban lifted for 1 user(s); their messages are marked as handled.", self.messages(response))
        self.assertIsNone(bans.active_ban(self.other))
        self.assertFalse(ModeratorMessage.objects.filter(handled=False).exists())
        self.assertTrue(self.log_in().wsgi_request.user.is_authenticated)

    def test_the_page_needs_a_login_attempt(self):
        response = Client().get(reverse("account_suspended"))
        self.assertRedirects(response, reverse("login"))

    def test_lifting_the_ban_lets_them_log_in_again(self):
        response = self.client.post(self.url, {"action": "lift_bans", "_selected_action": [str(self.other.pk)]})
        self.assertIn("Ban lifted for 1 user(s).", self.messages(response))
        response = self.log_in()
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertTrue(response.wsgi_request.user.is_authenticated)
