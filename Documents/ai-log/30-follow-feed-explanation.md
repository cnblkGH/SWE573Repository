# AI output 30: following users and the feed (#48)

The AI assistant's explanations and code snippets for #48, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 30.

# Part 1: what the issue needs

## 1. Storing follows

One `Follow` row per pair (follower, followed, created). Two database constraints make the rules hold whatever code writes the row: one follow per pair (`follow_once`) and no following yourself (`follow_not_self`). Deleting an account deletes its follows in both directions.

## 2. The profile

The profile shows "n followers · following n". A logged-in user sees "Follow" or "Unfollow", which are POST forms with a CSRF token (a link would let another site make someone follow by loading an image); the owner sees no button, and visitors see "Log in to follow", which comes back to the profile. Following twice or following yourself gives a message instead of an error page.

## 3. The feed

`/feed/` (login required) shows the new crafts and stories of the people the user follows, newest first, 20 per page. Crafts and stories are different tables, so the feed first selects only (id, date, kind) from each, joins them with `UNION ALL`, orders and pages that; then it loads just the crafts and stories of the current page, with their photos, categories, authors and crafts. The number of queries stays the same however long the feed gets.

A hidden craft, a hidden story and a story on a hidden craft are left out of every feed, staff included: the feed only ever shows public content, and staff moderate from the craft pages and the admin. An empty feed explains how to follow people and links to the People search.

## 4. Tests

Following, twice, yourself, the database rules, unfollowing, POST only, visitors, the profile's button and counts, deleted accounts; the feed's order, hidden items for a normal user and for staff, unfollowing, the empty message, paging, the query count and the header link.

# Part 2: snippets

## The feed rows

```python
def feed_rows(user):
    followed = user.following_links.values("followed")
    crafts = Craft.objects.filter(author__in=followed, is_hidden=False)
    stories = CraftStory.objects.filter(author__in=followed, is_hidden=False, craft__is_hidden=False)
    craft_rows = crafts.order_by().annotate(kind=Value("craft", output_field=CharField())).values("id", "created_at", "kind")
    story_rows = stories.order_by().annotate(kind=Value("story", output_field=CharField())).values("id", "created_at", "kind")
    return craft_rows.union(story_rows, all=True).order_by("-created_at", "-id")
```

## Loading the page

```python
def load_items(rows):
    rows = list(rows)
    craft_ids = [row["id"] for row in rows if row["kind"] == "craft"]
    story_ids = [row["id"] for row in rows if row["kind"] == "story"]
    crafts = Craft.objects.select_related("category", "author").prefetch_related("photos").in_bulk(craft_ids)
    stories = CraftStory.objects.select_related("craft", "author").in_bulk(story_ids)
    ...
```

## The rules in the database

```python
constraints = [
    models.UniqueConstraint(fields=["follower", "followed"], name="follow_once"),
    models.CheckConstraint(condition=~Q(follower=F("followed")), name="follow_not_self"),
]
```
