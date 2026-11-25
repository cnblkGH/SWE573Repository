from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from craft1.models import Craft, CraftStory
from craft1.tests import CraftTestBase
from moderation.models import Report

PASSWORD = "Str0ng-pass-word!"

DJANGO_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


class RegisterTests(TestCase):
    def post(self, **extra):
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        data.update(extra)
        return self.client.post(reverse("register"), data)

    def test_register_page_has_the_fields(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)
        for name in ["username", "email", "password1", "password2"]:
            self.assertContains(response, f'for="id_{name}"')
        self.assertContains(response, '<form method="post" novalidate>')

    def test_register_creates_the_user_logs_in_and_goes_home(self):
        response = self.post()
        self.assertRedirects(response, reverse("home"))
        user = User.objects.get(username="newuser")
        self.assertEqual(user.email, "new@example.com")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_password_is_stored_hashed(self):
        self.post()
        user = User.objects.get(username="newuser")
        self.assertNotEqual(user.password, PASSWORD)
        self.assertNotIn(PASSWORD, user.password)
        self.assertTrue(user.check_password(PASSWORD))

    def test_email_is_required(self):
        response = self.post(email="")
        self.assertTrue(response.context["form"].errors.get("email"))
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_username_already_used_in_any_case(self):
        User.objects.create_user("NewUser", password=PASSWORD)
        response = self.post()
        self.assertTrue(response.context["form"].errors.get("username"))
        self.assertEqual(User.objects.count(), 1)

    def test_email_already_used_in_any_case(self):
        User.objects.create_user("someone", email="New@Example.com", password=PASSWORD)
        response = self.post()
        self.assertIn(
            "An account with this email already exists.",
            response.context["form"].errors["email"],
        )

    def test_form_keeps_values_except_the_passwords(self):
        User.objects.create_user("newuser", password=PASSWORD)
        response = self.post()
        self.assertContains(response, 'value="newuser"')
        self.assertContains(response, 'value="new@example.com"')
        self.assertNotContains(response, PASSWORD)

    @override_settings(AUTH_PASSWORD_VALIDATORS=DJANGO_PASSWORD_VALIDATORS)
    def test_weak_password_is_rejected(self):
        response = self.post(password1="12345678", password2="12345678")
        self.assertTrue(response.context["form"].errors.get("password2"))
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_different_passwords_are_rejected(self):
        response = self.post(password2=PASSWORD + "x")
        self.assertTrue(response.context["form"].errors.get("password2"))
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_errors_are_listed_in_an_alert(self):
        response = self.post(email="")
        self.assertContains(response, 'role="alert"')
        self.assertContains(response, 'href="#id_email"')

    def test_logged_in_user_is_sent_home(self):
        user = User.objects.create_user("ayse", password=PASSWORD)
        self.client.force_login(user)
        response = self.client.get(reverse("register"))
        self.assertRedirects(response, reverse("home"))


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ayse", password=PASSWORD)

    def test_login_returns_to_the_previous_page(self):
        response = self.client.post(
            reverse("login"),
            {"username": "ayse", "password": PASSWORD, "next": reverse("craft_list")},
        )
        self.assertRedirects(response, reverse("craft_list"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_login_without_next_goes_home(self):
        response = self.client.post(reverse("login"), {"username": "ayse", "password": PASSWORD})
        self.assertRedirects(response, reverse("home"))

    def test_next_to_another_site_is_ignored(self):
        response = self.client.post(
            reverse("login"),
            {"username": "ayse", "password": PASSWORD, "next": "https://example.com/"},
        )
        self.assertRedirects(response, reverse("home"))

    def test_wrong_password_gives_one_message(self):
        response = self.client.post(reverse("login"), {"username": "ayse", "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please enter a correct username and password")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_unknown_username_gives_the_same_message(self):
        response = self.client.post(reverse("login"), {"username": "nobody", "password": "wrong"})
        self.assertContains(response, "Please enter a correct username and password")

    def test_logged_in_user_is_sent_away_from_login(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("login"))
        self.assertRedirects(response, reverse("home"))

    def test_logout_needs_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_logs_out_and_goes_home(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"), follow=True)
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "You have been logged out.")
        self.assertContains(response, ">Log in</a>")


class HeaderTests(TestCase):
    def test_visitor_sees_log_in_and_register(self):
        response = self.client.get(reverse("craft_list"))
        self.assertContains(response, f'href="{reverse("login")}?next=/crafts/"')
        self.assertContains(response, f'href="{reverse("register")}"')
        self.assertNotContains(response, "Log out")

    def test_login_page_link_has_no_next(self):
        response = self.client.get(reverse("login"))
        self.assertContains(response, f'href="{reverse("login")}"')
        self.assertNotContains(response, "?next=/accounts/login/")

    def test_user_sees_username_and_log_out(self):
        self.client.force_login(User.objects.create_user("ayse", password=PASSWORD))
        response = self.client.get(reverse("home"))
        self.assertContains(response, "ayse")
        self.assertContains(response, f'action="{reverse("logout")}"')
        self.assertContains(response, f'href="{reverse("delete_account")}"')
        self.assertNotContains(response, ">Log in</a>")
        self.assertNotContains(response, reverse("admin:index"))

    def test_staff_sees_admin(self):
        staff = User.objects.create_user("admin", password=PASSWORD, is_staff=True)
        self.client.force_login(staff)
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{reverse("admin:index")}"')


class DeleteAccountTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.story = CraftStory.objects.create(
            craft=self.craft, author=self.owner, text="My grandmother wove this pattern."
        )
        self.report = Report.objects.create(
            reporter=self.owner, craft=self.craft, reason=Report.Reason.OTHER
        )
        self.client.force_login(self.owner)

    def test_needs_login(self):
        self.client.logout()
        response = self.client.get(reverse("delete_account"))
        self.assertRedirects(
            response, f'{reverse("login")}?next={reverse("delete_account")}'
        )

    def test_wrong_password_keeps_the_account(self):
        response = self.client.post(reverse("delete_account"), {"password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The password is not correct.")
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())

    def test_right_password_deletes_the_account_and_logs_out(self):
        response = self.client.post(
            reverse("delete_account"), {"password": "test-pass-123"}, follow=True
        )
        self.assertRedirects(response, reverse("home"))
        self.assertFalse(User.objects.filter(pk=self.owner.pk).exists())
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "Your account has been deleted.")

    def test_crafts_stay_stories_and_reports_go(self):
        self.client.post(reverse("delete_account"), {"password": "test-pass-123"})
        self.craft.refresh_from_db()
        self.assertIsNone(self.craft.author)
        self.assertFalse(CraftStory.objects.filter(pk=self.story.pk).exists())
        self.assertFalse(Report.objects.filter(pk=self.report.pk).exists())

    def test_craft_page_shows_deleted_user(self):
        self.client.post(reverse("delete_account"), {"password": "test-pass-123"})
        response = self.client.get(self.craft.get_absolute_url())
        self.assertContains(response, "deleted user")

    def test_get_does_not_delete(self):
        self.client.get(reverse("delete_account"))
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(Craft.objects.filter(pk=self.craft.pk).exists())
