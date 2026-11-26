from django.urls import reverse

from .models import Category, Color, Craft, CraftPart, Material, Source
from .test_craft_form import CraftFormTestBase, management


class ExtrasTestBase(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)
        self.add_url = reverse("craft_add")

    def add(self, **extra):
        return self.client.post(self.add_url, self.form_data(**extra))

    def added(self):
        return Craft.objects.get(name="Iznik Tile")

    def not_added(self):
        return not Craft.objects.filter(name="Iznik Tile").exists()

    def existing_craft(self):
        craft = self.make_craft()
        craft.materials.add(self.material)
        photo = self.make_photo(craft)
        return craft, photo


class ColourTests(ExtrasTestBase):
    def test_colours_are_saved(self):
        red = Color.objects.get(name="Red")
        blue = Color.objects.get(name="Blue")
        self.add(colors=[red.pk, blue.pk])
        self.assertEqual(set(self.added().colors.all()), {red, blue})

    def test_colour_checkboxes_have_labels_and_swatches(self):
        red = Color.objects.get(name="Red")
        response = self.client.get(self.add_url)
        self.assertContains(response, 'class="swatch swatch-small')
        self.assertContains(response, f'style="background: {red.hex}"')
        self.assertContains(response, 'for="id_colors_0"')

    def test_colours_are_checked_on_edit(self):
        craft, _ = self.existing_craft()
        red = Color.objects.get(name="Red")
        craft.colors.add(red)
        response = self.client.get(reverse("craft_edit", args=[craft.pk]))
        self.assertContains(response, f'value="{red.pk}"')
        self.assertIn(red, response.context["form"].initial["colors"])


class MaterialTests(ExtrasTestBase):
    def test_existing_names_are_reused_in_any_case(self):
        wool = Material.objects.create(name="Wool")
        self.add(materials=[], new_materials="wool, Walnut, walnut")
        materials = set(self.added().materials.all())
        walnut = Material.objects.get(name__iexact="walnut")
        self.assertEqual(materials, {wool, walnut})
        self.assertEqual(Material.objects.filter(name__iexact="wool").count(), 1)
        self.assertEqual(Material.objects.filter(name__iexact="walnut").count(), 1)

    def test_list_and_typed_materials_together(self):
        self.add(new_materials="Cobalt")
        names = {material.name for material in self.added().materials.all()}
        self.assertEqual(names, {"Clay", "Cobalt"})

    def test_at_least_one_material(self):
        response = self.add(materials=[], new_materials=" , ")
        self.assertTrue(response.context["form"].errors.get("materials"))
        self.assertTrue(self.not_added())

    def test_too_long_material_name(self):
        response = self.add(new_materials="x" * 60)
        self.assertTrue(response.context["form"].errors.get("new_materials"))
        self.assertTrue(self.not_added())


class PartTests(ExtrasTestBase):
    def test_parts_are_saved_with_their_materials(self):
        brass = Material.objects.create(name="Brass")
        self.add(**management("parts", total=1), **{
            "parts-0-name": "Handle",
            "parts-0-material_names": "walnut, brass",
        })
        part = self.added().parts.get()
        self.assertEqual(part.name, "Handle")
        names = {material.name for material in part.materials.all()}
        self.assertEqual(names, {"walnut", "Brass"})
        self.assertIn(brass, part.materials.all())

    def test_empty_part_row_is_skipped(self):
        self.add(**management("parts", total=1), **{"parts-0-name": "", "parts-0-material_names": ""})
        self.assertEqual(self.added().parts.count(), 0)

    def test_part_needs_materials(self):
        response = self.add(**management("parts", total=1), **{
            "parts-0-name": "Handle",
            "parts-0-material_names": "",
        })
        self.assertTrue(response.context["parts"].forms[0].errors.get("material_names"))
        self.assertContains(response, "Part 1, Materials")
        self.assertTrue(self.not_added())

    def test_part_names_only_once_in_any_case(self):
        response = self.add(**management("parts", total=2), **{
            "parts-0-name": "Handle",
            "parts-0-material_names": "walnut",
            "parts-1-name": "handle",
            "parts-1-material_names": "horn",
        })
        self.assertContains(response, "Each part name can only be used once.")
        self.assertTrue(self.not_added())

    def test_part_is_filled_in_and_can_be_removed_on_edit(self):
        craft, photo = self.existing_craft()
        part = CraftPart.objects.create(craft=craft, name="Fringe")
        part.materials.add(self.material)
        url = reverse("craft_edit", args=[craft.pk])
        response = self.client.get(url)
        self.assertContains(response, 'value="Fringe"')
        self.assertContains(response, 'value="Clay"')
        data = self.edit_data([photo], **management("parts", total=1, initial=1))
        data.update({
            "parts-0-id": str(part.pk),
            "parts-0-name": "Fringe",
            "parts-0-material_names": "Clay",
            "parts-0-DELETE": "on",
        })
        self.client.post(url, data)
        self.assertFalse(CraftPart.objects.filter(pk=part.pk).exists())
        self.assertNotContains(self.client.get(craft.get_absolute_url()), "Fringe")


class AttributeTests(ExtrasTestBase):
    def rows(self, *pairs, initial=0):
        data = management("attributes", total=len(pairs), initial=initial)
        for number, (name, value) in enumerate(pairs):
            data[f"attributes-{number}-name"] = name
            data[f"attributes-{number}-value"] = value
        return data

    def test_attributes_are_saved_as_json(self):
        self.add(**self.rows(("Knots per cm²", "36"), ("Firing", "wood kiln"), ("", "")))
        self.assertEqual(self.added().attributes, {"Knots per cm²": "36", "Firing": "wood kiln"})

    def test_attribute_needs_a_value(self):
        response = self.add(**self.rows(("Firing", "")))
        self.assertTrue(response.context["attributes"].forms[0].errors.get("value"))
        self.assertTrue(self.not_added())

    def test_attribute_needs_a_name(self):
        response = self.add(**self.rows(("", "wood kiln")))
        self.assertTrue(response.context["attributes"].forms[0].errors.get("name"))
        self.assertTrue(self.not_added())

    def test_attribute_name_only_once(self):
        response = self.add(**self.rows(("Firing", "wood"), ("firing", "gas")))
        self.assertContains(response, "Each detail name can only be used once")
        self.assertTrue(self.not_added())

    def test_too_long_value(self):
        response = self.add(**self.rows(("Firing", "x" * 201)))
        self.assertTrue(response.context["attributes"].forms[0].errors.get("value"))

    def test_attributes_are_filled_in_and_can_be_removed_on_edit(self):
        craft, photo = self.existing_craft()
        craft.attributes = {"Knots per cm²": "36", "Firing": "wood kiln"}
        craft.save()
        url = reverse("craft_edit", args=[craft.pk])
        response = self.client.get(url)
        self.assertContains(response, 'value="36"')
        data = self.edit_data([photo], **self.rows(("Knots per cm²", "36"), ("Firing", "wood kiln"), initial=2))
        data["attributes-1-DELETE"] = "on"
        self.client.post(url, data)
        craft.refresh_from_db()
        self.assertEqual(craft.attributes, {"Knots per cm²": "36"})


class SourceFormTests(ExtrasTestBase):
    def test_sources_are_saved(self):
        self.add(**management("sources", total=2), **{
            "sources-0-url": "https://example.org/iznik",
            "sources-0-description": "",
            "sources-1-url": "",
            "sources-1-description": "Iznik museum guide",
        })
        self.assertEqual(self.added().sources.count(), 2)

    def test_empty_source_row_is_skipped(self):
        response = self.add(**management("sources", total=1), **{
            "sources-0-url": "",
            "sources-0-description": "",
            "sources-0-DELETE": "",
        })
        self.assertEqual(self.added().sources.count(), 0)
        self.assertEqual(response.status_code, 302)

    def test_bad_link_is_refused(self):
        response = self.add(**management("sources", total=1), **{
            "sources-0-url": "not a link",
            "sources-0-description": "",
        })
        self.assertTrue(response.context["sources"].forms[0].errors.get("url"))
        self.assertTrue(self.not_added())

    def test_emptied_source_on_edit_shows_the_rule(self):
        craft, photo = self.existing_craft()
        source = Source.objects.create(craft=craft, description="Old book")
        data = self.edit_data([photo], **management("sources", total=1, initial=1))
        data.update({"sources-0-id": str(source.pk), "sources-0-url": "", "sources-0-description": ""})
        response = self.client.post(reverse("craft_edit", args=[craft.pk]), data)
        self.assertContains(response, "Add a link, a description, or both.")
        self.assertTrue(Source.objects.filter(pk=source.pk, description="Old book").exists())

    def test_source_can_be_removed_on_edit(self):
        craft, photo = self.existing_craft()
        source = Source.objects.create(craft=craft, description="Old book")
        data = self.edit_data([photo], **management("sources", total=1, initial=1))
        data.update({
            "sources-0-id": str(source.pk),
            "sources-0-url": "",
            "sources-0-description": "Old book",
            "sources-0-DELETE": "on",
        })
        self.client.post(reverse("craft_edit", args=[craft.pk]), data)
        self.assertFalse(Source.objects.filter(pk=source.pk).exists())


class CategorySuggestionTests(ExtrasTestBase):
    def test_new_category_is_saved_as_pending(self):
        self.add(category="", new_category="Gourd  carving")
        category = self.added().category
        self.assertEqual(category.name, "Gourd carving")
        self.assertEqual(category.status, Category.Status.PENDING)
        self.assertEqual(category.suggested_by, self.owner)

    def test_craft_is_found_under_other(self):
        self.add(category="", new_category="Gourd carving")
        other = Category.objects.get(name="Other")
        response = self.client.get(reverse("craft_list"), {"category": other.pk})
        self.assertContains(response, "Iznik Tile")

    def test_pending_category_is_not_offered_to_others(self):
        self.add(category="", new_category="Gourd carving")
        self.client.force_login(self.other)
        response = self.client.get(self.add_url)
        names = [category.name for category in response.context["form"].fields["category"].queryset]
        self.assertNotIn("Gourd carving", names)

    def test_pending_category_stays_on_edit(self):
        self.add(category="", new_category="Gourd carving")
        craft = self.added()
        response = self.client.get(reverse("craft_edit", args=[craft.pk]))
        self.assertIn(craft.category, response.context["form"].fields["category"].queryset)

    def test_existing_approved_name_is_used(self):
        self.add(category="", new_category="textiles")
        self.assertEqual(self.added().category, self.category)
        self.assertEqual(Category.objects.filter(name__iexact="textiles").count(), 1)

    def test_existing_pending_name_is_reused(self):
        pending = Category.objects.create(name="Gourd carving", suggested_by=self.other)
        self.add(category="", new_category="gourd carving")
        self.assertEqual(self.added().category, pending)

    def test_rejected_name_is_refused(self):
        Category.objects.create(name="Gourd carving", status=Category.Status.REJECTED)
        response = self.add(category="", new_category="Gourd carving")
        self.assertTrue(response.context["form"].errors.get("new_category"))
        self.assertTrue(self.not_added())

    def test_not_both(self):
        response = self.add(new_category="Gourd carving")
        self.assertTrue(response.context["form"].errors.get("new_category"))
        self.assertTrue(self.not_added())

    def test_one_of_the_two_is_needed(self):
        response = self.add(category="")
        self.assertTrue(response.context["form"].errors.get("category"))
        self.assertTrue(self.not_added())

    def test_nothing_is_created_when_the_form_fails(self):
        self.add(category="", new_category="Gourd carving", name="")
        self.assertFalse(Category.objects.filter(name="Gourd carving").exists())


class AddRowTests(ExtrasTestBase):
    def test_add_another_buttons_and_empty_rows(self):
        response = self.client.get(self.add_url)
        for prefix in ["parts", "attributes", "sources"]:
            self.assertContains(response, f'data-prefix="{prefix}"')
            self.assertContains(response, f'<template id="{prefix}-empty">')
            self.assertContains(response, f'id="id_{prefix}-0-')
