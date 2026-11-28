# AI output 14: category review (#29)

The AI assistant's explanations and code snippets for #29, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 14.

# Part 1: what the issue needs

## 1. Where the decision happens

Suggestions are already saved as pending since #26, and the filters already count them as "Other". What's missing is the admin's side of UC-10: approve, merge or reject. All of it fits in the Django admin's Category page, with three actions and the same kind of intermediate page as the report actions in #28. No new pages on the site.

## 2. The list

The admin needs to see, per suggestion, what UC-10 step 2 says: the name, who suggested it, and how many crafts use it.

- the craft count: annotate `Count("crafts")` in `get_queryset()`, show it in a column, and make the number a link to the Crafts list filtered by that category (`?category__id__exact=<id>`), so the admin can look at the crafts before deciding
- pending first: return a `Case(...)` expression from `get_ordering()` (not an annotation name, see the correction in #28), then by name
- the status filter is already there

Renaming (UC-10 step 3, "optionally fixing the name") is just editing the name. The case-insensitive unique constraint from #15 already refuses a name that exists.

## 3. Approve

Set `status = "approved"` on the selected pending suggestions. Nothing else changes: their crafts already point at them, they just stop counting as "Other", and the category appears in the craft form and the filters. No confirmation page needed; it's easy to undo by editing the status.

## 4. Merge and reject both move crafts

UC-10 3a and 3b are the same operation with a different ending:

1. ask which **approved** category the crafts should go to (an intermediate page with one dropdown)
2. move the crafts: `Craft.objects.filter(category_id__in=ids).update(category=target)`
3. merge: delete the suggestions. Reject: mark them `rejected`

Keep rejected suggestions instead of deleting them: #26 refuses a suggested name that matches a rejected category, so the same idea isn't suggested over and over. Merged ones can go, because their name now lives on as the target category.

Do steps 2 and 3 in one `transaction.atomic()`. If deleting failed after the move, or the move failed halfway, you don't want crafts pointing at a deleted or half-changed category. Deleting only works *after* the move anyway, because `Craft.category` is `PROTECT`.

## 5. What the actions may touch

Only pending suggestions. The starter categories and anything already approved shouldn't be merged away by selecting too many rows by accident. And "Other" is special: it's where crafts go when nothing fits, and the filters rely on it. Never merge or reject it, whatever its status.

So the actions filter the selection to `status = pending` and name not "Other", skip the rest, and say how many were skipped. The target dropdown only offers approved categories, and the target itself is never one of the suggestions being changed.

Work with a list of ids: the admin's queryset is annotated with the craft count, and an annotated (grouped) queryset inside `update()`, `delete()` or `__in` is easy to get wrong. `values_list("pk", flat=True)` first, then plain `filter(pk__in=ids)`.

Put the three operations in small functions (`craft1/categories.py`), like the moderation services in #28, so they're testable on their own and the admin class stays short.

## 6. Deleting a category

A category with crafts can't be deleted (`PROTECT`). The admin already handles this: its delete page lists the crafts as "protected related objects" and refuses. Nothing to build, but worth a test so it stays that way.

## 7. Tests

Log in a superuser. Run the actions by posting to the changelist (`action`, `_selected_action`, and `apply` plus the chosen `category` for the second step).

- non-staff sent to the admin login
- pending first, suggester shown, craft count with the link
- renaming to an existing name in another case refused
- deleting a category with crafts refused
- approve: approved, offered in the craft form, its crafts no longer under "Other" but under it
- approve skips approved categories and "Other"
- merge: the first step asks where to and lists the suggestions with their craft counts; moves the crafts and deletes the suggestion; a pending target is refused; approved selections are skipped; only approved selected does nothing
- reject: moves the crafts, keeps it as rejected, no craft has a rejected category; the name can't be suggested again; a target is required; "Other" is never rejected

# Part 2: snippets while building

## 8. The operations

```python
def reviewable(categories):
    return categories.filter(status=Category.Status.PENDING).exclude(name__iexact=OTHER)


def reviewable_ids(categories, exclude=None):
    ids = reviewable(categories).values_list("pk", flat=True)
    return [pk for pk in ids if pk != exclude]


@transaction.atomic
def merge(suggestions, target):
    check_target(target)
    ids = reviewable_ids(suggestions, exclude=target.pk)
    moved = Craft.objects.filter(category_id__in=ids).update(category=target)
    Category.objects.filter(pk__in=ids).delete()
    return len(ids), moved


@transaction.atomic
def reject(suggestions, target):
    check_target(target)
    ids = reviewable_ids(suggestions, exclude=target.pk)
    moved = Craft.objects.filter(category_id__in=ids).update(category=target)
    Category.objects.filter(pk__in=ids).update(status=Category.Status.REJECTED)
    return len(ids), moved
```

## 9. The craft count with a link

```python
def get_queryset(self, request):
    return super().get_queryset(request).annotate(craft_total=Count("crafts"))

@admin.display(description="Crafts", ordering="craft_total")
def craft_count(self, obj):
    url = reverse("admin:craft1_craft_changelist")
    return format_html('<a href="{}?category__id__exact={}">{}</a>', url, obj.pk, obj.craft_total)
```

## 10. The target form

```python
class MoveCraftsForm(forms.Form):
    category = forms.ModelChoiceField(
        label="Move their crafts to",
        queryset=Category.objects.filter(status=Category.Status.APPROVED),
    )
```

The intermediate page from #28 can be reused: give it the list of labels to show ("Gourd carving (2 crafts)") instead of building them from craft and story objects.
