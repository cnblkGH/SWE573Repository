# AI output 35: collections (#53)

The AI assistant's explanations and code snippets for #53, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 35.

# Part 1: what the issue needs

## 1. The data

A `Collection` has an owner, a name, "public" (off by default) and a creation date. Its crafts are linked through `CollectionItem`, which keeps when each craft was added, so the collection can list the newest first. Rules in the database: a name once per owner, in any case ("Ideas" and "ideas" can't both exist), and a craft once per collection. Collections go with the owner's account; an item goes with its craft.

## 2. Saving from the craft page

Logged-in users get a small "Save to a collection" box next to the craft's facts: a list of their collections, or a name for a new one (not both, not neither). Typing a name they already use, in any case, saves into that collection instead of making a second one. Saving twice keeps one item and says so. The box lists the collections the craft is already in. Only crafts the user can see can be saved.

## 3. Who sees and who changes

| | Owner | Others |
| --- | --- | --- |
| Private collection | sees and changes | 404 |
| Public collection | sees and changes | sees; 403 on changes |

The owner's actions are on the collection page: rename, public or private, remove a craft, delete the collection (after a confirmation; the crafts stay on the site). All changes are POST forms.

## 4. Hidden crafts

A public collection can hold a craft that is later hidden. Its crafts are filtered with `visible_to()` for the viewer, so a hidden craft appears only for its owner and staff, and the craft counts on the profile leave hidden crafts out.

## 5. The profile

The profile gets a "Collections" section: public collections for everyone; the owner also sees private ones, marked "Private". "My collections" is added to the account menu.

## 6. Tests

Saving to a new and an existing collection, the order, twice, a name in another case, not both and not neither, someone else's collection, hidden crafts and visitors; private and public visibility, the profile list, hidden crafts inside, the query count; renaming, a duplicate name, removing, deleting, only the owner changing, and what goes with the account and the craft.

# Part 2: snippets

## The models

```python
class Collection(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="collections")
    name = models.CharField(max_length=80)
    public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    crafts = models.ManyToManyField(Craft, through="CollectionItem", related_name="collections")


class CollectionItem(models.Model):
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="items")
    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="collection_items")
    added_at = models.DateTimeField(auto_now_add=True)
```

## Who may see or change it

```python
def get_collection(request, pk, change=False):
    collection = get_object_or_404(Collection.objects.select_related("owner"), pk=pk)
    is_owner = request.user.is_authenticated and collection.owner_id == request.user.pk
    if not is_owner and not collection.public:
        raise Http404
    if change and not is_owner:
        raise PermissionDenied
    return collection, is_owner
```

## Newest first, only what the viewer may see

```python
added = CollectionItem.objects.filter(collection=collection, craft=OuterRef("pk")).values("added_at")[:1]
crafts = (
    Craft.objects.visible_to(request.user)
    .filter(pk__in=collection.items.values("craft"))
    .annotate(added_at=Subquery(added))
    .order_by("-added_at", "-pk")
)
```
