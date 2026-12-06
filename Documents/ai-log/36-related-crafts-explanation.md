# AI output 36: related crafts (#54)

The AI assistant's explanations and code snippets for #54, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 36.

# Part 1: what the issue needs

## 1. What makes crafts related

With techniques, tools and materials as shared lists (#46), crafts can be compared by what they have in common. A craft is related when it shares at least one technique, tool or material. The same country alone isn't enough, because two crafts from Türkiye can have nothing else in common.

## 2. The score

| Shared | Points |
| --- | --- |
| each technique | 10 |
| each tool | 3 |
| each material | 2 |
| same country | 1 |

A shared technique outweighs any number of shared materials in the sample data, so the huipil shows the Chinchero textile (backstrap weaving, backstrap loom, pick: 16 points) before the Suzani (needle and cotton: 5) and the Kente cloth (cotton: 2). Ties go by name. The materials of the craft itself are compared; the sample crafts list the materials of their parts there too.

## 3. One query

The shared techniques, tools and materials are counted in the database for every other craft (`Count(..., filter=..., distinct=True)`), the crafts with nothing shared are dropped, and the rest are ordered by score and cut to six. Only those six are loaded with their photos, techniques, tools and materials, which also give the labels. The number of queries doesn't grow with the number of crafts.

## 4. Hidden crafts

Related crafts use their own rule instead of `visible_to()`: crafts that aren't hidden, plus the viewer's own. Staff see hidden crafts everywhere else for moderation, but a recommendation isn't the place for them.

## 5. On the page

A "Related crafts" section after the comments shows up to six cards; each says what it shares ("Same technique: backstrap weaving", "Tools: backstrap loom, pick", "Materials: Cotton", "Also from Peru"). Without matches the section isn't shown.

## 6. Tests

The order with the huipil, leaving out the craft itself and unrelated crafts, no section without matches, the country bonus, hidden crafts for visitors, other users, staff and the contributor, at most six each once, and the query count.

# Part 2: snippets

## The scoring query

```python
crafts = (
    candidates(user)
    .exclude(pk=craft.pk)
    .annotate(
        shared_techniques=Count("techniques", filter=Q(techniques__in=techniques), distinct=True),
        shared_tools=Count("tools", filter=Q(tools__in=tools), distinct=True),
        shared_materials=Count("materials", filter=Q(materials__in=materials), distinct=True),
    )
    .filter(Q(shared_techniques__gt=0) | Q(shared_tools__gt=0) | Q(shared_materials__gt=0))
    .annotate(
        score=F("shared_techniques") * TECHNIQUE_POINTS
        + F("shared_tools") * TOOL_POINTS
        + F("shared_materials") * MATERIAL_POINTS
        + Case(When(country=craft.country, then=Value(COUNTRY_POINTS)), default=Value(0), output_field=IntegerField())
    )
    .order_by("-score", "name", "pk")[:LIMIT]
)
```

## Which crafts may be recommended

```python
def candidates(user):
    if user is not None and user.is_authenticated:
        return Craft.objects.filter(Q(is_hidden=False) | Q(author=user))
    return Craft.objects.filter(is_hidden=False)
```
