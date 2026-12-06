from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import SimpleTestCase
from django.urls import reverse

from . import sample
from .models import Craft, Measurement
from .test_craft_form import CraftFormTestBase, management
from .test_sample_data import SampleDataTestBase, test_data
from .units import from_base, plain, to_base


class UnitTests(SimpleTestCase):
    def test_to_the_base_unit_and_back(self):
        cases = [("40", "cm", "400.000"), ("1.2", "kg", "1200.000"), ("25", "in", "635.000"), ("3", "m", "3000.000"), ("15", "mm", "15.000")]
        for amount, unit, base in cases:
            with self.subTest(unit=unit):
                self.assertEqual(to_base(Decimal(amount), unit), Decimal(base))
                self.assertEqual(plain(from_base(Decimal(base), unit)), amount)


class MeasurementFormTestBase(CraftFormTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def rows(self, *rows, initial=0):
        data = management("measurements", total=len(rows), initial=initial)
        for number, row in enumerate(rows):
            for key, value in row.items():
                data[f"measurements-{number}-{key}"] = value
        return data

    def add(self, *rows):
        return self.client.post(reverse("craft_add"), self.form_data(**self.rows(*rows)))


class AddMeasurementTests(MeasurementFormTestBase):
    def test_measurements_are_saved_in_the_base_unit_and_shown_as_typed(self):
        response = self.add(
            {"kind": "weight", "amount": "1.2", "unit": "kg"},
            {"kind": "diameter", "amount": "40", "unit": "cm", "approximate": "on"},
        )
        craft = Craft.objects.get(name="Iznik Tile")
        self.assertRedirects(response, craft.get_absolute_url())
        weight = craft.measurements.get(kind="weight")
        self.assertEqual((weight.value, weight.unit, weight.approximate), (Decimal("1200.000"), "kg", False))
        page = self.client.get(craft.get_absolute_url())
        content = page.content.decode()
        self.assertIn("Diameter: about 40 cm", content)
        self.assertIn("Weight: 1.2 kg", content)
        self.assertLess(content.index("Diameter"), content.index("Weight: 1.2"))

    def test_an_empty_row_is_skipped(self):
        response = self.add({"kind": "", "amount": "", "unit": ""})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Measurement.objects.exists())

    def test_the_same_kind_twice_is_refused(self):
        response = self.add(
            {"kind": "height", "amount": "25", "unit": "cm"},
            {"kind": "height", "amount": "30", "unit": "cm"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Each measurement can only be given once (Height).")
        self.assertFalse(Craft.objects.filter(name="Iznik Tile").exists())

    def test_a_unit_that_doesnt_fit_the_kind_is_refused(self):
        for kind, unit, message in [("weight", "cm", "A weight is given in g or kg."), ("length", "kg", "A length is given in mm, cm, m or in.")]:
            with self.subTest(kind=kind):
                response = self.add({"kind": kind, "amount": "5", "unit": unit})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, message)
        self.assertFalse(Measurement.objects.exists())

    def test_zero_or_negative_is_refused(self):
        for amount in ["0", "-3"]:
            with self.subTest(amount=amount):
                response = self.add({"kind": "height", "amount": amount, "unit": "cm"})
                self.assertEqual(response.status_code, 200)
        self.assertFalse(Measurement.objects.exists())

    def test_form_page_has_the_measurements_section(self):
        response = self.client.get(reverse("craft_add"))
        self.assertContains(response, 'data-prefix="measurements"')
        self.assertContains(response, '<optgroup label="Weight">')
        self.assertContains(response, "Size notes")


class EditMeasurementTests(MeasurementFormTestBase):
    def setUp(self):
        super().setUp()
        self.craft = self.make_craft()
        self.photo = self.make_photo(self.craft)
        self.measurement = Measurement.objects.create(craft=self.craft, kind="length", value=Decimal("1800"), unit="cm", approximate=True)
        self.url = reverse("craft_edit", args=[self.craft.pk])

    def edit(self, **row):
        data = self.edit_data([self.photo], **self.rows({"id": self.measurement.pk, **row}, initial=1))
        return self.client.post(self.url, data)

    def test_the_form_shows_the_value_in_the_typed_unit(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'value="180.00"')

    def test_changing_and_removing(self):
        self.edit(kind="length", amount="185", unit="cm")
        self.measurement.refresh_from_db()
        self.assertEqual((self.measurement.value, self.measurement.approximate), (Decimal("1850.000"), False))
        self.edit(kind="length", amount="185", unit="cm", DELETE="on")
        self.assertFalse(Measurement.objects.exists())

    def test_deleting_the_craft_deletes_its_measurements(self):
        self.craft.delete()
        self.assertFalse(Measurement.objects.exists())


class MeasurementModelTests(MeasurementFormTestBase):
    def test_the_database_refuses_a_weight_in_cm_and_zero(self):
        craft = self.make_craft()
        for kind, value, unit in [("weight", "5", "cm"), ("height", "0", "cm")]:
            with self.subTest(kind=kind, value=value):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Measurement.objects.create(craft=craft, kind=kind, value=Decimal(value), unit=unit)

    def test_measurements_are_searchable(self):
        craft = self.make_craft(name="Plate")
        Measurement.objects.create(craft=craft, kind="diameter", value=Decimal("400"), unit="cm", approximate=True)
        response = self.client.get(reverse("craft_list"), {"q": "diameter"})
        self.assertEqual([item.name for item in response.context["page_obj"].object_list], ["Plate"])


class SampleMeasurementTests(SampleDataTestBase):
    def with_measurements(self, measurements):
        data = test_data()
        data["crafts"][0]["measurements"] = measurements
        self.write(data)
        return data

    def test_loaded_and_updated(self):
        self.with_measurements([{"kind": "length", "value": 180, "unit": "cm", "approximate": True}])
        self.run_command()
        rug = Craft.objects.get(name="Test rug")
        self.assertEqual(str(rug.measurements.get()), "Length: about 180 cm")
        self.with_measurements([{"kind": "length", "value": 185, "unit": "cm"}, {"kind": "weight", "value": 4, "unit": "kg"}])
        self.assertIn("Updated 1 craft.", self.run_command("--update"))
        self.assertEqual(sorted(str(item) for item in rug.measurements.all()), ["Length: 185 cm", "Weight: 4 kg"])
        self.assertIn("Nothing to update", self.run_command("--update"))

    def test_bad_measurements_are_refused(self):
        data = self.with_measurements([
            {"kind": "weight", "value": 4, "unit": "cm"},
            {"kind": "volume", "value": 1, "unit": "cm"},
            {"kind": "length", "value": 0, "unit": "cm"},
        ])
        problems = sample.validate(data, self.folder / "photos")
        self.assertIn('Craft 1 ("Test rug"): "cm" isn\'t a unit for weight.', problems)
        self.assertIn('Craft 1 ("Test rug"): measurement kind "volume" is unknown.', problems)
        self.assertIn('Craft 1 ("Test rug"): every measurement needs a value above zero.', problems)
