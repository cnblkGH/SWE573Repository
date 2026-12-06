import json
import shutil
import tempfile
from io import StringIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.storage import default_storage
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from PIL import Image

from filestore.models import StoredFile
from moderation.models import Report

from . import sample
from .models import Category, Craft, CraftPart, CraftStory, Material, Photo

TEMP_MEDIA = tempfile.mkdtemp()


def credit():
    return {"author": "Test Author", "license": "CC BY 4.0", "source": "https://example.org/photo"}


def test_data():
    return {
        "contributors": [
            {"username": "sample-ana", "first_name": "Ana", "last_name": "Silva"},
            {"username": "sample-ben"},
        ],
        "crafts": [
            {
                "name": "Test rug", "author": "sample-ana", "category": "Textiles", "country": "TR",
                "latitude": 37.87, "longitude": 32.49,
                "description": "A rug", "how_made": "Woven", "culture": "Anatolia",
                "materials": ["Wool"], "colors": ["Red", "Multicolour"],
                "attributes": {"Weave": "slit tapestry"},
                "sources": [{"url": "https://example.org/rug", "description": "About rugs"}],
                "photos": [
                    {"file": "rug-1.jpg", "alt": "A red rug", "credit": credit()},
                    {"file": "rug-2.jpg", "alt": "The back of the rug", "credit": credit()},
                ],
                "stories": [{"author": "sample-ben", "text": "I saw one like this."}],
            },
            {
                "name": "Test knife", "author": "sample-ben", "category": "Metalwork", "country": "NO",
                "latitude": 69.01, "longitude": 23.04, "precision": "region", "region_name": "Kautokeino",
                "description": "A knife", "how_made": "Forged", "culture": "Sámi",
                "materials": ["Steel"],
                "parts": [{"name": "Handle", "materials": ["Birch wood", "Antler"]}],
                "photos": [{"file": "knife-1.jpg", "alt": "A knife", "credit": credit()}],
                "reports": [{"reporter": "sample-ana", "reason": "wrong_info", "comment": "Check the region"}],
            },
            {
                "name": "Test carving", "author": "sample-ben", "suggest_category": "Stone carving", "country": "CA",
                "latitude": 64.23, "longitude": -76.54,
                "description": "A carving", "how_made": "Carved", "culture": "Inuit",
                "materials": ["Soapstone"],
                "photos": [{"file": "carving-1.jpg", "alt": "A stone bear", "credit": credit()}],
            },
        ],
    }


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class SampleDataTestBase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        (self.folder / "photos").mkdir()
        for name in ["rug-1.jpg", "rug-2.jpg", "knife-1.jpg", "carving-1.jpg"]:
            Image.new("RGB", (2400, 1200), "red").save(self.folder / "photos" / name, format="JPEG")
        self.write(test_data())

    def write(self, data):
        self.file = self.folder / "crafts.json"
        self.file.write_text(json.dumps(data), encoding="utf-8")

    def run_command(self, *args):
        out = StringIO()
        call_command("load_sample_data", "--file", str(self.file), *args, stdout=out)
        return out.getvalue()


class LoadTests(SampleDataTestBase):
    def test_everything_is_loaded(self):
        output = self.run_command()
        self.assertIn("Added 3 crafts, 4 photos, 2 contributors, 1 story, 1 report, 1 suggested category.", output)
        rug = Craft.objects.get(name="Test rug")
        self.assertEqual(rug.author.username, "sample-ana")
        self.assertEqual(rug.photos.count(), 2)
        self.assertEqual(set(rug.colors.values_list("name", flat=True)), {"Red", "Multicolour"})
        self.assertEqual(rug.attributes, {"Weave": "slit tapestry"})
        self.assertEqual(rug.sources.count(), 1)
        self.assertEqual(CraftStory.objects.get().craft, rug)
        knife = Craft.objects.get(name="Test knife")
        self.assertEqual(knife.location_precision, "region")
        self.assertEqual(set(CraftPart.objects.get().materials.values_list("name", flat=True)), {"Birch wood", "Antler"})
        self.assertEqual(Report.objects.get().craft, knife)
        carving = Craft.objects.get(name="Test carving")
        self.assertEqual(carving.category.status, Category.Status.PENDING)
        self.assertEqual(carving.category.suggested_by.username, "sample-ben")

    def test_photos_are_resized_with_alt_text_and_credit(self):
        self.run_command()
        photo = Photo.objects.get(craft__name="Test knife")
        self.assertEqual(photo.alt_text, "A knife")
        self.assertEqual(photo.caption, "Photo: Test Author, CC BY 4.0, https://example.org/photo")
        with photo.image.open("rb") as file, Image.open(file) as image:
            self.assertEqual(image.size, (1600, 800))

    def test_nobody_can_log_in_as_a_sample_contributor(self):
        self.run_command()
        user = User.objects.get(username="sample-ana")
        self.assertFalse(user.has_usable_password())
        self.assertFalse(self.client.login(username="sample-ana", password=""))

    def test_running_twice_adds_nothing(self):
        self.run_command()
        output = self.run_command()
        self.assertIn("Nothing to add", output)
        self.assertEqual(Craft.objects.count(), 3)
        self.assertEqual(Photo.objects.count(), 4)
        self.assertEqual(User.objects.filter(username__startswith="sample-").count(), 2)

    def test_without_photos(self):
        for path in (self.folder / "photos").iterdir():
            path.unlink()
        self.run_command("--without-photos")
        self.assertEqual(Craft.objects.count(), 3)
        self.assertEqual(Photo.objects.count(), 0)

    @override_settings(STORAGES={
        "default": {"BACKEND": "filestore.storage.DatabaseStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    })
    def test_photos_go_through_the_storage(self):
        self.run_command()
        names = list(Photo.objects.values_list("image", flat=True))
        self.assertEqual(StoredFile.objects.filter(name__in=names).count(), 4)


class BrokenDataTests(SampleDataTestBase):
    def assert_refused(self, data, *messages):
        self.write(data)
        with self.assertRaises(CommandError) as context:
            self.run_command()
        for message in messages:
            self.assertIn(message, str(context.exception))
        self.assertFalse(Craft.objects.exists())
        self.assertFalse(User.objects.filter(username__startswith="sample-").exists())

    def test_missing_photo(self):
        (self.folder / "photos" / "knife-1.jpg").unlink()
        self.assert_refused(test_data(), 'photo "knife-1.jpg" is missing')

    def test_several_problems_are_listed_together(self):
        data = test_data()
        data["crafts"][0]["country"] = "XX"
        data["crafts"][1]["author"] = "sample-nobody"
        data["crafts"][2]["photos"][0]["credit"]["license"] = ""
        self.assert_refused(
            data,
            '"XX" isn\'t a country code',
            'author "sample-nobody" isn\'t in the contributors',
            "needs a credit (license)",
        )

    def test_unknown_category_and_colour(self):
        data = test_data()
        data["crafts"][0]["category"] = "Spaceships"
        data["crafts"][0]["colors"] = ["Ultraviolet"]
        self.assert_refused(data, 'category "Spaceships"', "unknown colours: Ultraviolet")

    def test_usernames_need_the_prefix(self):
        data = test_data()
        data["contributors"].append({"username": "admin"})
        self.assert_refused(data, 'usernames must start with "sample-"')

    def test_invalid_json(self):
        self.file.write_text("{not json", encoding="utf-8")
        with self.assertRaisesMessage(CommandError, "isn't valid JSON"):
            self.run_command()

    def test_bad_attributes_are_refused_by_the_model(self):
        data = test_data()
        data["crafts"][2]["attributes"] = {"Weight": 5}
        self.assert_refused(data, "the value must be text")
        self.assertEqual([path for path in Path(TEMP_MEDIA).rglob("*") if path.is_file()], [])


class ContributorNameTests(SampleDataTestBase):
    def test_names_are_set(self):
        self.run_command()
        ana = User.objects.get(username="sample-ana")
        self.assertEqual((ana.first_name, ana.last_name), ("Ana", "Silva"))
        self.assertEqual(User.objects.get(username="sample-ben").get_full_name(), "")

    def test_names_of_existing_sample_contributors_are_updated(self):
        self.run_command()
        data = test_data()
        data["contributors"][1].update(first_name="Ben", last_name="Okafor")
        self.write(data)
        output = self.run_command()
        self.assertIn("Nothing to add", output)
        self.assertEqual(User.objects.get(username="sample-ben").get_full_name(), "Ben Okafor")

    def test_a_real_user_with_a_sample_name_keeps_its_name(self):
        User.objects.create_user("sample-ana", password="test-pass-123", first_name="Real")
        self.run_command()
        self.assertEqual(User.objects.get(username="sample-ana").first_name, "Real")

    def test_bad_names_are_refused(self):
        data = test_data()
        data["contributors"][0]["first_name"] = "x" * 151
        data["contributors"][1]["last_name"] = 42
        self.write(data)
        with self.assertRaises(CommandError) as raised:
            self.run_command()
        message = str(raised.exception)
        self.assertIn('Contributor "sample-ana": "first_name" must be text', message)
        self.assertIn('Contributor "sample-ben": "last_name" must be text', message)
        self.assertFalse(Craft.objects.exists())


class RemoveTests(SampleDataTestBase):
    def setUp(self):
        super().setUp()
        self.real_user = User.objects.create_user("ayse", password="test-pass-123")
        self.real_craft = Craft.objects.create(
            name="Real craft", description="x", how_made="x", culture="x",
            category=Category.objects.get(name="Textiles"), country="TR",
            latitude=1, longitude=1, author=self.real_user,
        )
        self.run_command()

    def test_remove_takes_away_only_the_sample_data(self):
        names = list(Photo.objects.values_list("image", flat=True))
        output = self.run_command("--remove")
        self.assertIn("Removed 3 crafts, 4 photos, 2 contributors", output)
        self.assertEqual(list(Craft.objects.all()), [self.real_craft])
        self.assertFalse(User.objects.filter(username__startswith="sample-").exists())
        self.assertTrue(User.objects.filter(pk=self.real_user.pk).exists())
        self.assertFalse(Category.objects.filter(name="Stone carving").exists())
        self.assertTrue(Category.objects.filter(name="Textiles").exists())
        self.assertFalse(Report.objects.exists())
        for name in names:
            self.assertFalse(default_storage.exists(name))

    def test_a_real_user_with_a_sample_name_is_kept(self):
        self.run_command("--remove")
        impostor = User.objects.create_user("sample-ana", password="test-pass-123")
        self.run_command("--remove")
        self.assertTrue(User.objects.filter(pk=impostor.pk).exists())

    def test_suggested_category_used_by_a_real_craft_is_kept(self):
        self.real_craft.category = Category.objects.get(name="Stone carving")
        self.real_craft.save()
        self.run_command("--remove")
        self.assertTrue(Category.objects.filter(name="Stone carving").exists())

    def test_remove_twice(self):
        self.run_command("--remove")
        self.assertIn("Nothing to remove", self.run_command("--remove"))


class UpdateTests(SampleDataTestBase):
    def setUp(self):
        super().setUp()
        self.real_user = User.objects.create_user("ayse", password="test-pass-123")
        self.real_craft = Craft.objects.create(
            name="Test rug", description="x", how_made="x", culture="x",
            category=Category.objects.get(name="Textiles"), country="TR",
            latitude=1, longitude=1, author=self.real_user, attributes={"Weave": "plain"},
        )
        self.real_craft.materials.set(sample.get_or_create_materials(["Steel"]))
        self.run_command()
        self.data = test_data()

    def test_existing_sample_crafts_are_updated(self):
        rug = self.data["crafts"][0]
        rug.update(attributes={"Motifs": "diamonds"}, tools="upright loom", materials=["Wool", "Cotton"])
        rug["photos"][1]["credit"]["author"] = "New Author"
        self.data["crafts"][1]["parts"][0]["materials"] = ["Birch wood", "Reindeer antler"]
        self.write(self.data)
        output = self.run_command("--update")
        self.assertIn("Updated 2 crafts, removed 1 unused material.", output)
        craft = Craft.objects.get(name="Test rug", author__username="sample-ana")
        self.assertEqual(craft.attributes, {"Motifs": "diamonds"})
        self.assertEqual(list(craft.tools.values_list("name", flat=True)), ["upright loom"])
        self.assertEqual(set(craft.materials.values_list("name", flat=True)), {"Wool", "Cotton"})
        captions = list(craft.photos.order_by("order").values_list("caption", flat=True))
        self.assertEqual(captions[1], "Photo: New Author, CC BY 4.0, https://example.org/photo")
        part = CraftPart.objects.get(name="Handle")
        self.assertEqual(set(part.materials.values_list("name", flat=True)), {"Birch wood", "Reindeer antler"})
        self.assertFalse(Material.objects.filter(name="Antler").exists())

    def test_a_replaced_material_used_by_a_real_craft_is_kept(self):
        self.data["crafts"][1]["materials"] = ["Carbon steel"]
        self.write(self.data)
        output = self.run_command("--update")
        self.assertIn("Updated 1 craft.", output)
        self.assertTrue(Material.objects.filter(name="Steel").exists())
        self.assertEqual(list(self.real_craft.materials.values_list("name", flat=True)), ["Steel"])

    def test_crafts_of_real_users_are_left_alone(self):
        self.data["crafts"][0]["attributes"] = {"Motifs": "diamonds"}
        self.write(self.data)
        self.run_command("--update")
        self.real_craft.refresh_from_db()
        self.assertEqual(self.real_craft.attributes, {"Weave": "plain"})

    def test_updating_twice_changes_nothing_the_second_time(self):
        self.data["crafts"][0]["tools"] = "upright loom"
        self.write(self.data)
        self.run_command("--update")
        self.assertIn("Nothing to update", self.run_command("--update"))

    def test_update_adds_no_crafts(self):
        Craft.objects.filter(name="Test carving").delete()
        self.assertIn("Nothing to update", self.run_command("--update"))
        self.assertFalse(Craft.objects.filter(name="Test carving").exists())


class CreditsAndContentTests(SampleDataTestBase):
    def test_credits_file(self):
        target = self.folder / "CREDITS.md"
        count = sample.write_credits(test_data(), target)
        self.assertEqual(count, 4)
        text = target.read_text(encoding="utf-8")
        self.assertIn("| knife-1.jpg | Test knife | Test Author | CC BY 4.0 | <https://example.org/photo> |", text)

    def test_credits_need_every_field(self):
        data = test_data()
        data["crafts"][0]["photos"][0]["credit"]["author"] = ""
        with self.assertRaises(sample.SampleDataError):
            sample.write_credits(data, self.folder / "CREDITS.md")

    def test_the_real_sample_file_is_valid_apart_from_the_photos(self):
        data = sample.read(sample.DEFAULT_FILE)
        self.assertEqual(sample.validate(data, sample.SAMPLE_DIR / "photos", with_photos=False), [])
        self.assertGreaterEqual(len(data["crafts"]), 13)
        countries = {item["country"] for item in data["crafts"]}
        self.assertGreaterEqual(len(countries), 10)

    def test_details_describe_the_object_not_how_it_was_made(self):
        data = sample.read(sample.DEFAULT_FILE)
        for item in data["crafts"]:
            made = f'{item.get("technique", "")}, {item.get("tools", "")}'.lower()
            for name, value in item.get("attributes", {}).items():
                with self.subTest(craft=item["name"], detail=name):
                    self.assertNotIn(name.lower(), {"loom", "firing", "weave", "technique", "tools"})
                    self.assertNotIn(value.lower(), made)

    def test_tool_names_are_consistent(self):
        data = sample.read(sample.DEFAULT_FILE)
        tools = {tool.strip() for item in data["crafts"] for tool in item.get("tools", "").split(",") if tool.strip()}
        self.assertEqual(len({tool.lower() for tool in tools}), len(tools))
        for tool in tools:
            with self.subTest(tool=tool):
                self.assertNotIn(f"{tool}s", tools)

    def test_one_material_for_wool(self):
        data = sample.read(sample.DEFAULT_FILE)
        names = {name for item in data["crafts"] for name in item["materials"]}
        self.assertNotIn("Sheep wool", names)
        wool = [item["name"] for item in data["crafts"] if "Wool" in item["materials"]]
        self.assertIn("Chinchero textile", wool)
