# AI output 34: activity for owners (#52)

The AI assistant's explanations and code snippets for #52, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 34.

# Part 1: what the issue needs

## 1. Which events

Owners aren't told when something happens to their content. Each of these writes one `Activity` row for the owner:

| Event | Written by | Text |
| --- | --- | --- |
| hidden | the moderation service, for crafts, stories and comments | An admin hid your craft "Kilim". (with the reason) |
| shown | the moderation service, only if it was hidden | An admin showed your craft "Kilim" again. |
| comment | `comment_add` | Mehmet commented on "Kilim": "Which loom…" |
| appreciation | `appreciate`, only when new | Mehmet appreciated "Kilim". |
| follow | `follow`, only when new | Mehmet started following you. |
| craft follow | `craft_follow`, only when new | Mehmet started following "Kilim". |

Each row keeps the text, the reason (for hidden), a link to the item and whether it was read. The text is written once, so it stays readable even if the craft is renamed later.

## 2. One place for the rule

Every event goes through `record()`, which skips it when the person who acted is the owner: a staff member hiding their own craft, or a comment on your own craft. The admin actions pass the staff member as the actor, so this works for hiding too. Pressing "Appreciate" or "Follow" twice creates one event, because the event is only written when a new row was created.

## 3. Reading the activity

The owner's profile gets an "Activity" section at the top, newest first, 20 per page, with the reason under hidden events and "New" on unread ones. Opening the profile marks them read, after the page has decided which ones to mark as new. Only the owner sees the section; visitors, other users and staff don't.

## 4. The count in the menu

The account menu shows the number of unread events next to the username and as "Activity (n new)". A context processor gives the templates a function instead of a number, so the count query only runs when a logged-in page draws the menu, once per page. No email is sent, since the site has none.

## 5. Tests

Hiding a craft from the craft list and from the report list, showing again, showing something that wasn't hidden, stories and comments, staff hiding their own; comments, appreciations and both follows, twice, your own actions, long comments; the list for the owner with reasons and "New", marking read and the menu count, nobody else seeing it, deleting the account, the query count.

# Part 2: snippets

## The one rule

```python
def record(user, kind, text, link, actor=None, reason=""):
    if user is None or (actor is not None and actor.pk == user.pk):
        return None
    return Activity.objects.create(
        user=user, kind=kind, text=truncatechars(text, Activity.MAX_TEXT), link=link, reason=reason
    )
```

## Hiding writes the event

```python
def hide(target, reason, actor=None):
    target.is_hidden = True
    target.hidden_reason = reason
    target.save(update_fields=["is_hidden", "hidden_reason"])
    activity.hidden(target, reason, actor)
    close_open_reports(target, Report.Status.RESOLVED)
```

## The count, only when drawn

```python
def activity(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {"unread_activity": lambda: Activity.objects.filter(user=user, read=False).count()}
```
