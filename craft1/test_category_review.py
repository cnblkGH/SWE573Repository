from django.contrib.auth.models import User
from django.urls import reverse

from .models import Category, Craft
from .tests import CraftTestBase

CHANGELIST = "admin:craft1_category_changelist"


class CategoryReviewTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.boss = User.objects.create_superuser("boss", password="test-pass-123")
        self.client.force_login(self.boss)
        self.url = reverse(CHANGELIST)
        self.pending = Category.objects.create(name="Gourd carving", suggested_by=self.owner)
        self.first = self.make_craft(name="Painted gourd", category=self.pending)
        self.second = self.make_craft(name="Gourd bowl", category=self.pending)
        self.ceramics = Category.objects.get(name="Ceramics")
        self.other_category = Category.objects.get(name="Other")

    def act(self, action, selected, **extra):
        data = {"action": action, "_selected_action": [str(category.pk) for category in selected]}
        data.update(extra)
        return self.client.post(self.url, data)

    def refresh(self, *objects):
        for obj in objects:
            obj.refresh_from_db()


class CategoryListTests(CategoryReviewTestBase):
    def test_non_staff_cant_open_the_admin(self):
        self.client.force_login(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response.url)

    def test_pending_first_with_suggester_and_craft_count(self):
        response = self.client.get(self.url)
        rows = list(response.context["cl"].result_list)
        self.assertEqual(rows[0], self.pending)
        self.assertEqual(rows[0].craft_total, 2)
        self.assertContains(response, "ayse")
        self.assertContains(response, f'?category__id__exact={self.pending.pk}">2</a>')

    def test_rename_to_an_existing_name_is_refused(self):
        url = reverse("admin:craft1_category_change", args=[self.pending.pk])
        response = self.client.post(url, {"name": "ceramics", "status": "pending", "suggested_by": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A category with this name already exists.")
        self.refresh(self.pending)
        self.assertEqual(self.pending.name, "Gourd carving")

    def test_category_with_crafts_cant_be_deleted(self):
        response = self.client.post(
            reverse("admin:craft1_category_delete", args=[self.pending.pk]), {"post": "yes"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "protected")
        self.assertTrue(Category.objects.filter(pk=self.pending.pk).exists())


class ApproveTests(CategoryReviewTestBase):
    def test_approve_makes_it_a_normal_category(self):
        response = self.act("approve_suggestions", [self.pending], index="0")
        self.assertEqual(response.status_code, 302)
        self.refresh(self.pending)
        self.assertEqual(self.pending.status, Category.Status.APPROVED)
        self.client.force_login(self.other)
        form = self.client.get(reverse("craft_add")).context["form"]
        self.assertIn(self.pending, form.fields["category"].queryset)
        response = self.client.get(reverse("craft_list"), {"category": self.other_category.pk})
        self.assertNotContains(response, "Painted gourd")
        response = self.client.get(reverse("craft_list"), {"category": self.pending.pk})
        self.assertContains(response, "Painted gourd")

    def test_approved_and_other_are_skipped(self):
        self.other_category.status = Category.Status.PENDING
        self.other_category.save()
        self.act("approve_suggestions", [self.ceramics, self.other_category], index="0")
        self.refresh(self.other_category)
        self.assertEqual(self.other_category.status, Category.Status.PENDING)


class MergeTests(CategoryReviewTestBase):
    def test_first_step_asks_where_to(self):
        response = self.act("merge_suggestions", [self.pending])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Move their crafts to")
        self.assertContains(response, "Gourd carving (2 crafts)")
        choices = list(response.context["form"].fields["category"].queryset)
        self.assertIn(self.ceramics, choices)
        self.assertNotIn(self.pending, choices)

    def test_merge_moves_the_crafts_and_deletes_the_suggestion(self):
        response = self.act("merge_suggestions", [self.pending], apply="Merge", category=self.ceramics.pk)
        self.assertEqual(response.status_code, 302)
        self.refresh(self.first, self.second)
        self.assertEqual(self.first.category, self.ceramics)
        self.assertEqual(self.second.category, self.ceramics)
        self.assertFalse(Category.objects.filter(pk=self.pending.pk).exists())

    def test_merge_needs_an_approved_target(self):
        another = Category.objects.create(name="Calabash art")
        response = self.act("merge_suggestions", [self.pending], apply="Merge", category=another.pk)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("category"))
        self.refresh(self.first)
        self.assertEqual(self.first.category, self.pending)

    def test_merge_skips_approved_categories(self):
        self.act("merge_suggestions", [self.pending, self.ceramics], apply="Merge", category=self.other_category.pk)
        self.assertTrue(Category.objects.filter(pk=self.ceramics.pk).exists())
        self.assertFalse(Category.objects.filter(pk=self.pending.pk).exists())

    def test_only_approved_selected_does_nothing(self):
        response = self.act("merge_suggestions", [self.ceramics])
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Category.objects.filter(pk=self.ceramics.pk).exists())


class RejectTests(CategoryReviewTestBase):
    def test_reject_moves_the_crafts_and_keeps_it_as_rejected(self):
        self.act("reject_suggestions", [self.pending], apply="Reject", category=self.other_category.pk)
        self.refresh(self.pending, self.first, self.second)
        self.assertEqual(self.pending.status, Category.Status.REJECTED)
        self.assertEqual(self.first.category, self.other_category)
        self.assertEqual(self.second.category, self.other_category)
        self.assertFalse(Craft.objects.filter(category__status=Category.Status.REJECTED).exists())

    def test_rejected_name_cant_be_suggested_again(self):
        self.act("reject_suggestions", [self.pending], apply="Reject", category=self.other_category.pk)
        self.client.force_login(self.other)
        response = self.client.post(reverse("craft_add"), {"name": "x", "category": "", "new_category": "gourd carving"})
        self.assertTrue(response.context["form"].errors.get("new_category"))

    def test_reject_needs_a_target(self):
        response = self.act("reject_suggestions", [self.pending], apply="Reject", category="")
        self.assertEqual(response.status_code, 200)
        self.refresh(self.pending)
        self.assertEqual(self.pending.status, Category.Status.PENDING)

    def test_other_is_never_rejected(self):
        self.other_category.status = Category.Status.PENDING
        self.other_category.save()
        self.act("reject_suggestions", [self.other_category], apply="Reject", category=self.ceramics.pk)
        self.refresh(self.other_category)
        self.assertEqual(self.other_category.status, Category.Status.PENDING)
