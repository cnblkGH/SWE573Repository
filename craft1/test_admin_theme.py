import re

from django.contrib.auth.models import Permission, User
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from accounts.models import ModeratorMessage
from moderation.models import Report

from .models import Category
from .tests import CraftTestBase

AA = 4.5
PAIRS = [
    ("--header-color", "--header-bg"),
    ("--header-branding-color", "--header-bg"),
    ("--header-link-color", "--header-bg"),
    ("--primary-fg", "--primary"),
    ("--breadcrumbs-fg", "--breadcrumbs-bg"),
    ("--breadcrumbs-link-fg", "--breadcrumbs-bg"),
    ("--body-fg", "--body-bg"),
    ("--body-quiet-color", "--body-bg"),
    ("--link-fg", "--body-bg"),
    ("--link-hover-color", "--body-bg"),
    ("--link-fg", "--darkened-bg"),
    ("--body-quiet-color", "--darkened-bg"),
    ("--body-fg", "--selected-row"),
    ("--link-fg", "--selected-row"),
    ("--button-fg", "--button-bg"),
    ("--button-fg", "--button-hover-bg"),
    ("--button-fg", "--default-button-bg"),
    ("--button-fg", "--default-button-hover-bg"),
]


def css():
    with open(finders.find("craft1/admin.css"), encoding="utf-8") as file:
        return file.read()


def variables(selector):
    block = re.search(re.escape(selector) + r"\s*\{(.*?)\}", css(), re.S).group(1)
    return dict(re.findall(r"(--[\w-]+):\s*(#[0-9a-fA-F]{6});", block))


def luminance(color):
    channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first, second):
    lighter, darker = sorted([luminance(first), luminance(second)], reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


class AdminThemeTests(TestCase):
    def test_the_admin_loads_the_site_colours(self):
        boss = User.objects.create_superuser("boss", password="test-pass-123")
        login = self.client.get(reverse("admin:login"))
        self.assertContains(login, "craft1/admin.css")
        self.client.force_login(boss)
        for url in [reverse("admin:index"), reverse("admin:craft1_craft_changelist")]:
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), "craft1/admin.css")

    def test_the_header_and_buttons_use_the_site_browns(self):
        light = variables('html[data-theme="light"],\n:root')
        self.assertEqual(light["--header-bg"], "#4f3019")
        self.assertEqual(light["--button-bg"], "#6b4226")
        self.assertEqual(light["--header-branding-color"], "#f2c46d")
        self.assertEqual(variables('html[data-theme="dark"]')["--header-bg"], "#2e1d10")

    def test_both_themes_define_the_same_colours(self):
        light = variables('html[data-theme="light"],\n:root')
        dark = variables('html[data-theme="dark"]')
        self.assertEqual(set(light), set(dark))
        self.assertEqual(dark, variables("@media (prefers-color-scheme: dark) {\n    :root"))

    def test_the_text_colours_meet_wcag_aa(self):
        for theme, selector in [("light", 'html[data-theme="light"],\n:root'), ("dark", 'html[data-theme="dark"]')]:
            colours = variables(selector)
            for foreground, background in PAIRS:
                with self.subTest(theme=theme, foreground=foreground, background=background):
                    self.assertGreaterEqual(contrast(colours[foreground], colours[background]), AA)


class NeedsAttentionTests(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(self.boss)
        self.craft = self.make_craft()

    def box(self):
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, "Needs attention")
        return response

    def test_two_open_reports_are_counted_and_linked(self):
        third = User.objects.create_user("zeynep", password="test-pass-123")
        Report.objects.create(craft=self.craft, reporter=self.other, reason=Report.Reason.OTHER)
        Report.objects.create(craft=self.craft, reporter=third, reason=Report.Reason.OTHER)
        Report.objects.create(
            craft=self.craft, reporter=self.staff, reason=Report.Reason.OTHER, status=Report.Status.DISMISSED
        )
        response = self.box()
        url = f'{reverse("admin:moderation_report_changelist")}?status__exact=open'
        self.assertContains(response, f'<a href="{url}"><span class="count">2</span> open reports</a>', html=True)
        listing = self.client.get(url)
        self.assertEqual(listing.context["cl"].result_count, 2)

    def test_pending_categories_are_counted_and_linked(self):
        Category.objects.create(name="Basketry", status=Category.Status.PENDING)
        response = self.box()
        url = f'{reverse("admin:craft1_category_changelist")}?status__exact=pending'
        self.assertContains(response, f'<a href="{url}"><span class="count">1</span> category suggestion to review</a>', html=True)

    def test_unhandled_messages_from_banned_accounts_are_counted_and_linked(self):
        ModeratorMessage.objects.create(user=self.other, text="Please check again.")
        ModeratorMessage.objects.create(user=self.other, text="Still waiting.")
        ModeratorMessage.objects.create(user=self.other, text="Old one.", handled=True)
        response = self.box()
        url = f'{reverse("admin:accounts_moderatormessage_changelist")}?handled__exact=0'
        self.assertContains(response, f'<a href="{url}"><span class="count">2</span> messages from banned accounts</a>', html=True)
        listing = self.client.get(url)
        self.assertEqual(listing.context["cl"].result_count, 2)

    def test_nothing_waiting(self):
        Category.objects.filter(status=Category.Status.PENDING).exclude(name__iexact="Other").delete()
        response = self.box()
        self.assertContains(response, "Nothing waiting")
        self.assertNotContains(response, 'class="count"')

    def test_staff_without_the_permission_dont_see_the_counts(self):
        Report.objects.create(craft=self.craft, reporter=self.other, reason=Report.Reason.OTHER)
        helper = User.objects.create_user("helper", password="test-pass-123", is_staff=True)
        helper.user_permissions.add(Permission.objects.get(codename="view_craft"))
        self.client.force_login(helper)
        response = self.box()
        self.assertNotContains(response, 'class="count"')
