from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from craft1.tests import CraftTestBase


@override_settings(DEBUG=False, ROOT_URLCONF="config.test_urls")
class ErrorPageTests(CraftTestBase):
    def assert_error_page(self, response, status, template, heading):
        self.assertEqual(response.status_code, status)
        self.assertTemplateUsed(response, template)
        self.assertContains(response, heading, status_code=status)
        self.assertContains(response, "<title>", status_code=status)

    def test_unknown_url_gives_the_404_page(self):
        response = self.client.get("/no-such-page/")
        self.assert_error_page(response, 404, "404.html", "Page not found")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, f'href="{reverse("craft_list")}"', status_code=404)
        self.assertContains(response, f'href="{reverse("home")}"', status_code=404)

    def test_hidden_craft_of_someone_else_gives_the_404_page(self):
        craft = self.make_craft(is_hidden=True)
        self.client.force_login(self.other)
        response = self.client.get(craft.get_absolute_url())
        self.assert_error_page(response, 404, "404.html", "Page not found")

    def test_someone_elses_edit_url_gives_the_403_page(self):
        craft = self.make_craft()
        self.client.force_login(self.other)
        response = self.client.get(reverse("craft_edit", args=[craft.pk]))
        self.assert_error_page(response, 403, "403.html", "You can't open this page")
        self.assertContains(response, "mehmet", status_code=403)

    def test_bad_request_gives_the_400_page(self):
        response = self.client.get("/test-bad-request/")
        self.assert_error_page(response, 400, "400.html", "Something is wrong with this request")

    def test_crash_gives_the_500_page_without_details_and_is_logged(self):
        client = Client(raise_request_exception=False)
        with self.assertLogs("django.request", level="ERROR") as logs:
            response = client.get("/test-crash/")
        self.assertEqual(response.status_code, 500)
        self.assertTemplateUsed(response, "500.html")
        self.assertTemplateNotUsed(response, "base.html")
        self.assertContains(response, "Something went wrong", status_code=500)
        for detail in ["RuntimeError", "Traceback", "Test crash", "SECRET_KEY", "DATABASE"]:
            self.assertNotContains(response, detail, status_code=500)
        self.assertIn("Test crash for the 500 page", "\n".join(logs.output))

    def test_expired_form_gives_the_friendly_csrf_page(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        response = client.post(reverse("logout"))
        self.assert_error_page(response, 403, "403_csrf.html", "This form has expired")
        self.assertNotContains(response, "Reason (only shown with DEBUG on)", status_code=403)
        self.assertIn("_auth_user_id", client.session)

    def test_form_with_a_valid_token_still_works(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        page = client.get(reverse("home"))
        token = page.cookies["csrftoken"].value
        response = client.post(reverse("logout"), {"csrfmiddlewaretoken": token})
        self.assertEqual(response.status_code, 302)


@override_settings(DEBUG=True, ROOT_URLCONF="config.test_urls")
class DebugPageTests(TestCase):
    def test_debug_still_shows_django_details(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Using the URLconf defined in", status_code=404)
        self.assertTemplateNotUsed(response, "404.html")

    def test_debug_shows_the_csrf_reason(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(User.objects.create_user("ayse", password="test-pass-123"))
        response = client.post(reverse("logout"))
        self.assertContains(response, "Reason (only shown with DEBUG on)", status_code=403)
