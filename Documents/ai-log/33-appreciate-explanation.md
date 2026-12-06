# AI output 33: appreciate a craft (#51)

The AI assistant's explanations and code snippets for #51, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 33.

# Part 1: what the issue needs

## 1. Appreciate, not rate

The demo feedback asked for ratings. A star rating on a ritual mask or a family kilim judges someone's heritage, and one low score looks like an insult. "Appreciate" only says "I value this": logged-in users can appreciate a craft once and take it back, and the craft shows how many did.

## 2. The rules

- One `Appreciation` per user and craft; the database refuses a second one, and pressing the button twice keeps one.
- Contributors can't appreciate their own craft (no button, and the view refuses it).
- Visitors see "Log in to appreciate", which comes back to the craft.
- Only crafts the user can see; appreciations go with the user's account and with the craft.

## 3. The button

"Appreciate" and "Appreciated" are POST forms with a CSRF token, so they work without JavaScript; after pressing, the page comes back to the button (`#appreciate`). "Appreciated" is marked as pressed for screen readers and takes the appreciation back.

## 4. The count on the cards

The list and the profile show "n appreciations" on each card that has any. Counting per card would add a query for every craft; instead one subquery in the list's query counts them for the whole page, so the number of queries stays the same.

## 5. Tests

Appreciating, twice, taking it back, visitors, owners, POST only, hidden crafts, deleted accounts; the count on the list and the profile, and the list's query count.

# Part 2: snippets

## The count as a subquery

```python
def with_appreciations(self):
    counts = (
        Appreciation.objects.filter(craft=OuterRef("pk"))
        .order_by()
        .values("craft")
        .annotate(total=Count("pk"))
        .values("total")[:1]
    )
    return self.annotate(appreciation_count=Coalesce(Subquery(counts, output_field=IntegerField()), Value(0)))
```

## The view

```python
@login_required
@require_POST
def appreciate(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    if craft.author_id == request.user.id:
        messages.error(request, "You can't appreciate your own craft.")
    else:
        Appreciation.objects.get_or_create(user=request.user, craft=craft)
    return redirect(f"{craft.get_absolute_url()}#appreciate")
```
