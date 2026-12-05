from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

HEADER = "Indigenous Crafts Showcase Administration"


class AdminSiteTests(TestCase):
    def test_login_page_shows_the_site_name(self):
        response = self.client.get(reverse("admin:login"))
        self.assertContains(response, HEADER)
        self.assertContains(response, "Indigenous Crafts Showcase Admin</title>")
        self.assertNotContains(response, "Django administration")

    def test_index_shows_the_index_title(self):
        staff = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, HEADER)
        self.assertContains(response, "Crafts, moderation and users")

    def test_view_site_link_goes_to_the_home_page(self):
        staff = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, f'href="{reverse("home")}"')
