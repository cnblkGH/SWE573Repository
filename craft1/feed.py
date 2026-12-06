from django.db.models import CharField, F, Q, Value

from .models import Comment, Craft, CraftStory

PAGE_SIZE = 20


def rows(queryset, kind, date="created_at"):
    return (
        queryset.order_by()
        .annotate(row_id=F("pk"), row_date=F(date), kind=Value(kind, output_field=CharField()))
        .values("row_id", "row_date", "kind")
    )


def feed_rows(user):
    people = user.following_links.values("followed")
    crafts = user.craft_follows.values("craft")
    new_crafts = Craft.objects.filter(author__in=people, is_hidden=False)
    stories = CraftStory.objects.filter(
        Q(author__in=people) | Q(craft__in=crafts), is_hidden=False, craft__is_hidden=False
    ).exclude(author=user)
    comments = Comment.objects.filter(craft__in=crafts, is_hidden=False, craft__is_hidden=False).exclude(author=user)
    updates = Craft.objects.filter(pk__in=crafts, is_hidden=False, changed_at__isnull=False)
    return (
        rows(new_crafts, "craft")
        .union(rows(stories, "story"), rows(comments, "comment"), rows(updates, "update", "changed_at"), all=True)
        .order_by("-row_date", "-row_id")
    )


def load_items(rows):
    rows = list(rows)
    ids = {kind: [row["row_id"] for row in rows if row["kind"] == kind] for kind in ("craft", "story", "comment", "update")}
    crafts = Craft.objects.select_related("category", "author").prefetch_related("photos").in_bulk(
        ids["craft"] + ids["update"]
    )
    found = {
        "craft": crafts,
        "update": crafts,
        "story": CraftStory.objects.select_related("craft", "author").in_bulk(ids["story"]),
        "comment": Comment.objects.select_related("craft", "author").in_bulk(ids["comment"]),
    }
    items = []
    for row in rows:
        item = found[row["kind"]].get(row["row_id"])
        if item is not None:
            items.append((row["kind"], item))
    return items
