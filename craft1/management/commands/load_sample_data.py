from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from craft1 import sample


class Command(BaseCommand):
    help = "Load the sample crafts from craft1/sample_data/crafts.json, or remove them with --remove."

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(sample.DEFAULT_FILE), help="The JSON file to read.")
        parser.add_argument("--remove", action="store_true", help="Remove what this command added.")
        parser.add_argument(
            "--without-photos", action="store_true", help="Load the crafts without photos, to try it before the photos are there."
        )
        parser.add_argument("--write-credits", action="store_true", help="Write CREDITS.md from the photo credits.")
        parser.add_argument(
            "--update",
            action="store_true",
            help="Update the dates, maker, details, techniques, tools, size, date made, measurements, materials, stories and photo captions of sample crafts already loaded, add missing comments, follows, appreciations and collections, and fill in empty glossary descriptions and groups.",
        )

    def handle(self, *args, **options):
        path = Path(options["file"])
        try:
            data = sample.read(path)
            if options["remove"]:
                message = sample.summary(sample.remove(data), "Removed")
            elif options["update"]:
                message = sample.update_summary(sample.update(data, path.parent / "photos"))
            elif options["write_credits"]:
                credits_file = Path(settings.BASE_DIR) / "CREDITS.md"
                count = sample.write_credits(data, credits_file)
                message = f"Wrote {count} photo credits to {credits_file}."
            else:
                counts = sample.load(data, path.parent / "photos", with_photos=not options["without_photos"])
                message = sample.summary(counts, "Added")
        except sample.SampleDataError as error:
            lines = "\n".join(f"- {problem}" for problem in error.problems)
            raise CommandError(f"The sample data has problems, nothing was changed:\n{lines}")
        self.stdout.write(self.style.SUCCESS(message))
