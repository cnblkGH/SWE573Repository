# AI output 29: profile pages and People search (#47)

The AI assistant's explanations and code snippets for #47, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 29.

# Part 1: what the issue needs

## 1. What a profile shows, and to whom

The profile at `/users/<username>/` shows the display name, the username, when they joined, their crafts as cards (like the list) and their stories with a link to each craft. Everything goes through `visible_to()`:

| Viewer | Crafts | Stories |
| --- | --- | --- |
| Visitor or another user | not hidden | not hidden, on a craft they can see |
| The owner | also their hidden ones, with the reason and an edit link | also their hidden ones, with the reason, edit and delete links |
| Staff | everything, with the reason | everything |

A story is only listed when its craft is visible to the viewer, so a story never leads to a craft the viewer can't open. An unknown or inactive username gives the 404 page.

## 2. Two lists on one page

Crafts (12 per page) and stories (10 per page) are paged separately with `page` and `stories_page`; each page link keeps the other parameter. The card and the page links become shared templates, also used by the craft list.

## 3. Links to the profile

The contributor on the craft page and the author of each story link to the profile. A craft whose contributor deleted their account shows "deleted user" without a link. "My profile" is added to the account menu.

## 4. People in the search

The search gets two tabs, "Crafts (n)" and "People (n)". People are users with at least one craft or story the viewer can see, so an account with nothing to show can't be found. Each word must appear in the first name, last name or username, with accents ignored like the craft search, using PostgreSQL's `unaccent` extension (one migration).

## 5. Tests

What visitors, other users, the owner and staff see; the reasons and edit links; 404 for unknown and inactive users; paging; the query count of the profile; the author links and "deleted user"; the account menu; the People search with names, accents, only people with something visible, and the tab counts.

# Part 2: snippets

## People

```python
def contributors(viewer):
    crafts = Craft.objects.visible_to(viewer)
    stories = CraftStory.objects.visible_to(viewer).filter(craft__in=crafts)
    return User.objects.filter(
        Q(pk__in=crafts.values("author")) | Q(pk__in=stories.values("author")),
        is_active=True,
    )


def search_people(viewer, text):
    words = terms(text)
    if not words:
        return User.objects.none()
    people = contributors(viewer).annotate(
        people_text=Concat("first_name", Value(" "), "last_name", Value(" "), "username")
    )
    for word in words:
        people = people.filter(people_text__unaccent__icontains=word)
    return people.order_by("first_name", "last_name", "username")
```

## The profile's stories

```python
stories = (
    CraftStory.objects.visible_to(request.user)
    .filter(author=person, craft__in=visible)
    .select_related("craft")
    .order_by("-created_at", "-id")
)
```

## The link

```python
@register.filter
def profile_link(user):
    if user is None:
        return "deleted user"
    return format_html('<a href="{}">{}</a>', reverse("profile", args=[user.username]), display_name(user))
```
