# AI output 32: following a craft (#50)

The AI assistant's explanations and code snippets for #50, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 32.

# Part 1: what the issue needs

## 1. What following a craft means

A craft doesn't post anything itself, so following it means seeing what happens to it: new stories, new comments and meaningful changes by its contributor. These go into the feed from #48, next to the new crafts and stories of the people the user follows. A `CraftFollow` row per user and craft, unique per pair. The contributor can't follow their own craft (they will get their own activity list in #52). The craft page shows "n followers" for everyone, never the names, and a Follow / Following button for logged-in users.

## 2. A meaningful change

A follower wants to know when a craft really changed, not about every save. In the craft form, a save counts as meaningful when:

- the description changed
- materials were ticked or unticked, or new ones typed
- photos were added or removed
- parts were added, removed or changed

Then `Craft.changed_at` is set. A fixed typo in the name, a new alt text or a changed source doesn't set it. Adding a craft doesn't either: that is already the "new craft" item for the people following its contributor.

## 3. The feed with four kinds

The feed stays one database query that combines rows of (id, date, kind) with `UNION ALL`:

| Kind | From | Date |
| --- | --- | --- |
| craft | followed people's new crafts | created |
| story | stories by followed people or on followed crafts | created |
| comment | comments on followed crafts | created |
| update | followed crafts with a meaningful change | `changed_at` |

Stories from followed people and from followed crafts are one query with an OR, so a story by someone you follow on a craft you follow appears once. Your own stories and comments are left out. Every kind leaves out hidden items and items on hidden crafts, so a followed craft that gets hidden drops out with all of its items. The page is still loaded in a fixed number of queries.

## 4. Tests

Following, unfollowing, twice, your own craft, hidden crafts, visitors, the count without names; what counts as a change (typo, photo, description, materials, parts, a new craft); the feed with comments, stories, updates, hidden crafts, hidden and own comments, a story once, the order across kinds, and the query count.

# Part 2: snippets

## The change check

```python
def changed_meaningfully(form, photos, parts):
    return bool(
        {"description", "materials"} & set(form.changed_data)
        or form.cleaned_data.get("new_materials")
        or photos.new_objects
        or photos.deleted_objects
        or parts.new_objects
        or parts.deleted_objects
        or parts.changed_objects
    )
```

## Rows with the same columns

```python
def rows(queryset, kind, date="created_at"):
    return (
        queryset.order_by()
        .annotate(row_id=F("pk"), row_date=F(date), kind=Value(kind, output_field=CharField()))
        .values("row_id", "row_date", "kind")
    )
```

## Stories once

```python
stories = CraftStory.objects.filter(
    Q(author__in=people) | Q(craft__in=crafts), is_hidden=False, craft__is_hidden=False
).exclude(author=user)
```
