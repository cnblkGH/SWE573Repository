from django.core.management.base import BaseCommand

from craft1.search import rebuild_all


class Command(BaseCommand):
    help = "Rebuild the search text of every craft."

    def handle(self, *args, **options):
        count = rebuild_all()
        self.stdout.write(self.style.SUCCESS(f"Rebuilt the search text of {count} {'craft' if count == 1 else 'crafts'}."))
