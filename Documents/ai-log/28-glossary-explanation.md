# AI output 28: techniques, tools and materials with descriptions, and material groups (#46)

The AI assistant's explanations and code snippets for #46, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 28.

# Part 1: what the issue needs

## 1. Wood and birch wood

The sample data has "Wood" and "Birch wood", "Wool" and "Alpaca wool", "Glass" and "Glass beads" as separate materials, so the Wood filter misses the Sámi knife and the bağlama. Three ways were compared:

| Option | What it means | Problem |
| --- | --- | --- |
| Merge the kinds into "Wood" | One material | Loses what the craft is really made of |
| Tag each craft with both | The contributor adds "Wood" and "Birch wood" | Depends on every contributor remembering it |
| "Kind of" link | Birch wood is a kind of Wood, set once | Needs a rule for the filter and the search |

The third keeps the specific material on the craft page and fixes the filter for every craft at once. One level ("Birch wood" → "Wood") covers the sample data; a deeper tree would need recursive queries and a way to show it, for little gain. The rules: not itself, not a kind of a kind, and a material with kinds can't become a kind. Only admins set the link; a contributor picks or types the most specific material they know, and a typed material has no group until an admin sets one, so nobody puts a material in the wrong group by accident.

## 2. Techniques and tools as lists

Free text can't be explained, linked or merged, and the same tool appears under several names. `Technique` and `Tool` become models like `Material` (name unique in any case, a description) with many-to-many fields on the craft. The existing text is split on commas by a data migration; "Saw" and "saw" become one entry. Three migrations (schema, data, removing the old fields) keep the data step in its own transaction.

## 3. Where descriptions are shown

- On the craft page, an entry with a description is a button that opens a popover: it works with a click and with the keyboard (it is a button), closes with Escape or a click elsewhere, and only one is open at a time. Entries without a description stay plain tags, so nothing opens empty. For a kind, the text starts with "A kind of wood."
- A glossary page lists every entry with its description, its broader material or kinds, and the crafts that use it. It only lists entries used by crafts the visitor can see, and only those crafts, so a hidden craft's name or terms never appear there.

## 4. The form

"Techniques" and "Tools" are one text field each, comma separated. With JavaScript they become a tag field with suggestions from the existing names (Tom Select, already used for the filters); without it they stay a plain text field. On save the names are matched in any case, so typing "Saw" uses "saw". The material checklist shows each broader material with its kinds indented under it.

## 5. The filter and the search

`with_material()` looks up the material and its kinds in the craft and in its parts. The filter list also shows a broader material when only its kinds are used, with the kinds indented. The search text gets the broader material next to each material, so "wood" finds the spruce soundboard, and "Matched in" says "material: Spruce (a kind of wood)".

## 6. Merging

The material merge from #37 becomes general (materials, techniques, tools). For materials the kinds of the merged materials move to the kept one, or to its group if it is itself a kind, so the one-level rule still holds.

## 7. Sample data and tests

A `glossary` section in `crafts.json` holds the descriptions and groups. The loader fills in only empty descriptions and missing groups, so changes made in the admin are kept on the next deploy. Tests cover the group rules, the filter, the list, the search, the form, the craft page, the glossary with hidden crafts, merging, the loader, and the query counts of the craft page and the glossary.

# Part 2: snippets

## The group rules

```python
def clean(self):
    super().clean()
    parent = self.parent
    if parent is None:
        return
    if self.pk and parent.pk == self.pk:
        raise ValidationError({"parent": "A material can't be a kind of itself."})
    if parent.parent_id:
        raise ValidationError({
            "parent": f"{parent} is itself a kind of {parent.parent}. Choose a material that isn't a kind of another."
        })
    if self.pk and self.kinds.exists():
        raise ValidationError({
            "parent": f"{self} has kinds of its own, so it can't be a kind of another material."
        })
```

## The filter

```python
def with_material(self, material):
    ids = [material.pk, *material.kinds.values_list("pk", flat=True)]
    return self.filter(Q(materials__in=ids) | Q(parts__materials__in=ids)).distinct()
```

## Grouped order

```python
def grouped(self):
    return self.annotate(
        group_name=Lower(Coalesce("parent__name", "name")),
        is_kind=Case(When(parent__isnull=True, then=Value(0)), default=Value(1)),
        lower_name=Lower("name"),
    ).order_by("group_name", "is_kind", "lower_name")
```

## Keeping groups when merging

```python
def regroup(ids, target):
    if target.parent_id in ids:
        target.parent = None
        target.save(update_fields=["parent"])
    group = target.parent or target
    kinds = Material.objects.filter(parent__in=ids).exclude(pk=target.pk)
    kinds.update(parent=group)
```

## The popover

```js
termButtons.forEach((button) => new bootstrap.Popover(button));
document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    termButtons.forEach((button) => bootstrap.Popover.getInstance(button).hide());
});
```
