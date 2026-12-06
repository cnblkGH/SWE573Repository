from django.db.models import Value
from django.db.models.fields import CharField

from .models import Craft, CraftStory

PAGE_SIZE = 20


def feed_rows(user):
    followed = user.following_links.values("followed")
    crafts = Craft.objects.filter(author__in=followed, is_hidden=False)
    stories = CraftStory.objects.filter(author__in=followed, is_hidden=False, craft__is_hidden=False)
    craft_rows = crafts.order_by().annotate(kind=Value("craft", output_field=CharField())).values("id", "created_at", "kind")
    story_rows = stories.order_by().annotate(kind=Value("story", output_field=CharField())).values("id", "created_at", "kind")
    return craft_rows.union(story_rows, all=True).order_by("-created_at", "-id")


def load_items(rows):
    rows = list(rows)
    craft_ids = [row["id"] for row in rows if row["kind"] == "craft"]
    story_ids = [row["id"] for row in rows if row["kind"] == "story"]
    crafts = Craft.objects.select_related("category", "author").prefetch_related("photos").in_bulk(craft_ids)
    stories = CraftStory.objects.select_related("craft", "author").in_bulk(story_ids)
    items = []
    for row in rows:
        found = crafts if row["kind"] == "craft" else stories
        item = found.get(row["id"])
        if item is not None:
            items.append((row["kind"], item))
    return items
