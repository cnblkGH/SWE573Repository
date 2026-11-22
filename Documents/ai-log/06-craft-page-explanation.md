# AI output 06: craft page (#21)

The AI assistant's explanations and code snippets for #21, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 6.

## 1. A detail page in Django

A detail page is three small pieces:

- a **URL** with the object's id in it: `path("crafts/<int:pk>/", views.craft_detail, name="craft_detail")`. `<int:pk>` only matches numbers, so `/crafts/abc/` is a 404 before your view even runs.
- a **view** that loads one object or answers 404 if there isn't one. `get_object_or_404()` does exactly that.
- a **template** that shows it.

Add `get_absolute_url()` to the model as well, returning `reverse("craft_detail", args=[self.pk])`. The admin then shows a "View on site" button, and later pages (map popups, cards, search results) can link with `{{ craft.get_absolute_url }}` instead of building the URL themselves.

## 2. Hidden crafts are a 404, not a 403

The rule from the data model is that hidden crafts are visible to their owner and staff only. The simplest correct way: don't fetch from `Craft.objects`, fetch from `Craft.objects.visible_to(request.user)`, and pass that queryset to `get_object_or_404()`. A hidden craft is then simply "not found" for everyone else.

A 404 is better than a 403 ("forbidden") here: a 403 would confirm the craft exists and was hidden, which is itself information.

## 3. How many database queries

This page touches many tables: category, author, photos, materials, parts and their materials, colours, sources, stories and their authors. If the template just loops over `craft.photos.all` and so on, Django runs one query per relation, and for parts one more **per part** for its materials. That's the "N+1 queries" problem: the page gets slower with every part or story.

Two tools fix it:
- `select_related("category", "author")`: for foreign keys pointing *from* the craft. Joins them into the main query.
- `prefetch_related("photos", "materials", "parts__materials", ...)`: for everything with several rows. One extra query per relation, no matter how many rows.

The number of queries then stays the same for a craft with 1 part or 20. That can be tested: count the queries for a small craft and a big one, and check they're equal.

## 4. The location and privacy

`public_location()` is the only thing the template may use for the map. Never write `craft.latitude` or `craft.longitude` into the page, not even into a hidden field or a `data-` attribute: anything in the HTML is visible with "View source".

To hand the location to JavaScript, use Django's `json_script` filter: `{{ location|json_script:"craft-location" }}`. It writes a `<script type="application/json">` block that is escaped correctly, and the script reads it with `JSON.parse(...)`. That's safer than building JavaScript from template variables by hand.

On the map: an exact location gets a marker; a region-only location gets a circle (about 10 km across, matching the rounding) and the region name, so it's clear it's an area, not a point.

Test it directly: create a region-only craft with known coordinates and check that those exact numbers don't appear anywhere in the response.

## 5. What goes on the page

Following wireframe 2:

- top: name, category and country, and the buttons (Edit / Delete for the owner, Report for logged-in users who aren't the owner). Until those issues are done, the buttons are disabled placeholders.
- left: the main photo with thumbnails under it; right: the small map and the key facts (maker, contributor and date, technique, tools, size, year).
- under that: materials (and parts with their own materials), colours, attributes as a small two-column table.
- full width: description, how it was made, culture / community, sources, stories.

Leave out what's empty: no "Size" heading for a craft without a size. `{% if %}` around each block.

User-written text (description, stories) can contain line breaks. `linebreaksbr` (or `linebreaks`) turns them into HTML without turning off escaping.

Sources are links typed by users. Open them normally, but add `rel="nofollow noopener"` so search engines don't treat them as your recommendations.

## 6. Stories on the page

Stories are separate user content, each with an author and date. Show them under the craft's text, newest or oldest first (pick one and keep it). They can be hidden by admins like crafts, so the same visibility rule applies to them.

## 7. Accessibility for this page

- one `h1`: the craft's name
- headings in order (`h2` for sections), so screen reader users can jump between them
- every photo needs its alt text; the thumbnails that switch the main photo are buttons, not links, and need a label ("Show photo 2")
- colour swatches always next to the colour's name
- the map is extra; everything it shows (region name, country) must also be in the text

## 8. View tests

The interesting tests are about rules, not about HTML details:
- 200 for a visible craft, 404 for a hidden one (as a visitor, as another user), 200 for the owner and staff, 404 for an id that doesn't exist
- for a region-only craft, `assertNotContains(response, "<exact latitude>")`
- query count stays the same for a small and a big craft
- the "deleted user" case

`self.client.force_login(user)` logs a test user in without going through the login page.

# Part 2: snippets while building

## 9. The view

```python
from django.shortcuts import get_object_or_404, render

from .models import Craft


def craft_detail(request, pk):
    crafts = (
        Craft.objects.visible_to(request.user)
        .select_related("category", "author")
        .prefetch_related(
            "photos",
            "materials",
            "parts__materials",
            "colors",
            "sources",
            "stories__author",
        )
    )
    craft = get_object_or_404(crafts, pk=pk)
    return render(request, "craft1/craft_detail.html", {
        "craft": craft,
        "location": craft.public_location(),
    })
```

## 10. Reading the location in JavaScript

```html
{{ location|json_script:"craft-location" }}
<script>
  const loc = JSON.parse(document.getElementById("craft-location").textContent);
  const map = L.map("craft-map").setView([loc.latitude, loc.longitude],
                                         loc.precision === "region" ? 9 : 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  if (loc.precision === "region") {
    L.circle([loc.latitude, loc.longitude], { radius: 8000 }).addTo(map);
  } else {
    L.marker([loc.latitude, loc.longitude]).addTo(map);
  }
</script>
```

The map's `div` needs a height in CSS (e.g. `height: 250px`), or Leaflet draws nothing.

## 11. Switching the main photo

```html
<img id="main-photo" src="{{ first.image.url }}" alt="{{ first.alt_text }}" class="img-fluid">

{% for photo in photos %}
  <button type="button" class="photo-thumb" aria-label="Show photo {{ forloop.counter }}"
          data-src="{{ photo.image.url }}" data-alt="{{ photo.alt_text }}">
    <img src="{{ photo.image.url }}" alt="">
  </button>
{% endfor %}

<script>
  document.querySelectorAll(".photo-thumb").forEach((button) => {
    button.addEventListener("click", () => {
      const main = document.getElementById("main-photo");
      main.src = button.dataset.src;
      main.alt = button.dataset.alt;
    });
  });
</script>
```

The thumbnail image has an empty `alt` because the button's `aria-label` already says what it does; otherwise a screen reader reads both.

## 12. Attributes and colours in the template

```html
{% if craft.attributes %}
  <table class="table table-sm">
    {% for name, value in craft.attributes.items %}
      <tr><th scope="row">{{ name }}</th><td>{{ value }}</td></tr>
    {% endfor %}
  </table>
{% endif %}

{% for color in craft.colors.all %}
  <span class="swatch" style="background: {{ color.hex }}"></span> {{ color.name }}
{% endfor %}
```

Putting `color.hex` into a `style` attribute is safe here only because the model's check constraint guarantees it's a `#rrggbb` value.

## 13. Counting queries in a test

```python
from django.db import connection
from django.test.utils import CaptureQueriesContext


def count_queries(self, url):
    with CaptureQueriesContext(connection) as context:
        self.client.get(url)
    return len(context.captured_queries)
```

Compare the count for a craft with one photo and one part with a craft with several of each; they should be equal.

# Part 3: the hidden story bug

## 14. Why the hidden story shows

The craft itself goes through `visible_to()`, but the stories don't. `prefetch_related("stories__author")` loads **all** of the craft's stories, and the view passes `craft.stories.all()` to the template, which (because of the prefetch) is exactly that full list. Nothing between the database and the template checks `is_hidden` for stories.

The tests didn't catch it because none of them creates a hidden story. The issue's acceptance criteria had it ("Hidden stories are not shown to visitors or other users"), but no test was written for that line.

## 15. Filtering a prefetch

`prefetch_related()` takes either a name or a `Prefetch` object. A `Prefetch` lets you give the queryset used for the related rows, so the filter happens in the same single query:

```python
from django.db.models import Prefetch

Prefetch(
    "stories",
    queryset=CraftStory.objects.visible_to(request.user).select_related("author"),
    to_attr="visible_stories",
)
```

- `queryset=` decides which stories are loaded: here the same `visible_to()` rule as for crafts, so the author and staff still see a hidden story and everyone else doesn't.
- `select_related("author")` inside it replaces the old `stories__author` prefetch.
- `to_attr="visible_stories"` puts the result in a plain list on the craft (`craft.visible_stories`). Without it, the filtered result would be stored under `craft.stories.all()`, which looks like "all stories" to anyone reading the template later. A separate name makes it obvious that this list is filtered.

Then pass `craft.visible_stories` to the template instead of `craft.stories.all()`.

The number of queries doesn't change: it's still one query for the stories.

## 16. Showing the author that their story is hidden

The author (and staff) still see a hidden story, so mark it, like the craft's banner: a small "Hidden by admin" note on that story, with the reason. Otherwise the author has no idea why others can't see it.

## 17. Tests for it

One test per rule, with a hidden story created in `setUp()`:
- a visitor doesn't see its text
- another logged-in user doesn't see it
- its author sees it, with the "hidden" note
- staff see it

Keep the existing query count test: it now also checks that the filtered prefetch is still one query.

## 18. Looking for the same mistake elsewhere

Anywhere a relation of a visible object is shown, ask whether the related rows have their own visibility. On this page, only stories do: photos, parts, sources and colours have no `is_hidden`. Reports will need the same thought later, but they're never shown on public pages.

