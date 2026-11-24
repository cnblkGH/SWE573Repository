# AI output 08: search, filters and list view (#23)

The AI assistant's explanations and code snippets for #23, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 8.

## 1. Filters in the URL

Search and filter forms use `method="get"`, so the choices end up in the URL: `/crafts/?q=kilim&country=TR`. That gives three things for free:

- a filtered list can be bookmarked or shared
- the back button returns to the previous filters
- the server needs no session or state: each request carries everything

`POST` is for changing data (adding a craft, sending a report). Searching changes nothing, so it's `GET`.

## 2. One piece of code for the list and the map

FR-05 says the map uses the same filters as the list. If the list view and the map JSON view each read the URL parameters themselves, they'll drift apart the first time one of them changes. Put the filtering in **one place** that both views call:

1. start from the crafts the user may see: `Craft.objects.visible_to(request.user)`
2. apply the filters from the URL
3. each view then adds what it needs (pagination for the list, the JSON fields for the map)

The order matters: visibility first, then filters. A filter can never make a hidden craft appear.

## 3. A Django form for the filters

A `forms.Form` with optional fields is a good fit, even though nothing is saved:

- it turns URL text into real values (a `ModelChoiceField` turns `?category=3` into the Category object, or rejects it)
- it renders the inputs, with labels and the current value selected
- it validates: `?category=abc` or `?country=XX` is simply invalid

For filters, an invalid value should be **ignored**, not shown as an error: someone with an old bookmark should still see results. After `form.is_valid()`, `form.cleaned_data` contains only the fields that were valid, so `cleaned_data.get("category")` is `None` for a bad value, and that filter is skipped. Just don't display the form's errors on the page.

An empty form (no parameters at all) is "unbound": `is_valid()` is `False` and there's no `cleaned_data`, so check `form.is_bound` first or use `request.GET or None` carefully.

## 4. What each filter does

- **search (`q`)**: `name__icontains=q`. Matches part of the name, any case. On PostgreSQL that's `ILIKE '%kilim%'`. Fine for a few hundred crafts; full-text search would be the next step if it ever grows.
- **country**: an exact match on the country code.
- **category**: an exact match, with one special rule from the data model: crafts whose category is still **pending** are shown under **"Other"** until an admin approves the suggestion. So the "Other" filter is `category = Other OR category is pending`. Pending categories themselves are never offered in the dropdown.
- **material**: use the existing `with_material()`, which already looks in the craft's materials **and** its parts' materials and removes duplicates.
- **colour**: an exact match on one colour. With a single colour, a craft can't match twice, so no `distinct()` is needed. (Picking several colours at once would need it.)

## 5. Only useful choices in the dropdowns

A country dropdown with all 250 countries, where most return nothing, is frustrating. Fill the dropdowns from what's actually there:

- countries: the distinct country codes of the visible crafts, sorted by name
- categories: the approved ones
- materials: those used by a visible craft or by one of its parts
- colours: those used by a visible craft

Set these in the form's `__init__`, since they depend on the data at request time. A fixed `choices=` list in the class would be computed once when the server starts.

## 6. Pagination

`Paginator(queryset, 12)` splits the results into pages. Use `paginator.get_page(number)`, not `page()`: `get_page` returns the last page for a number that's too high and the first page for nonsense like `?page=abc`, instead of raising an error.

The page links must keep the filters. Build the query string from `request.GET` without `page`, and add `&page=N` to it in the links. Otherwise clicking "Next" throws the filters away.

The paginator needs a stable order, or the same craft can show up on two pages. The craft model's `ordering = ["-created_at", "-id"]` already gives one.

## 7. The list page

Following wireframe 1's "List" option: a grid of cards, each with the main photo, the name, country and category, and a link to the craft page. Above it the filters and the number of results; below it the pagination.

When nothing matches: say so ("No crafts found") and offer a way out (a link that clears the filters). An empty grid without text looks like the page didn't load.

Prefetch the photos and `select_related` the category, like on the map, so 12 cards don't mean 24 extra queries.

## 8. The map with filters

The map page gets the same filter row. Since the JSON view uses the same filtering, the map only has to pass the current URL's parameters on: `fetch(url + window.location.search)`. Submitting the filter form reloads the page with the new parameters, and the map loads the matching pins. A Map / List switch links to the other view with the same query string.

## 9. Accessibility

- every filter field needs a visible `<label>` (or a hidden one); a dropdown whose first option says "All countries" still needs a label for screen readers
- the result count ("12 crafts found") in an element with `role="status"`, so a screen reader announces it after filtering
- pagination in `<nav aria-label="Pages">`, with `aria-current="page"` on the current page
- the cards' images get the photo's alt text; the card's link text is the craft's name

## 10. Tests

- each filter alone and some combined, in the list **and** the map JSON (they share the code, but test both views)
- the material filter with a material that's only in a part, and that the craft appears once
- "Other" includes pending categories; pending categories aren't offered
- hidden crafts never in the results (except for their owner)
- invalid parameters give a normal 200 page with all results
- page 2 keeps the filters in its links; a page number that's too high shows the last page
- the query count for the list doesn't grow with the number of results

# Part 2: snippets while building

## 11. The form

```python
from django import forms
from django_countries import countries


class CraftFilterForm(forms.Form):
    q = forms.CharField(required=False, max_length=100, label="Search")
    country = forms.ChoiceField(required=False, label="Country")
    category = forms.ModelChoiceField(queryset=Category.objects.none(), required=False,
                                      label="Category", empty_label="All categories")

    def __init__(self, *args, crafts, **kwargs):
        super().__init__(*args, **kwargs)
        codes = set(crafts.values_list("country", flat=True))
        self.fields["country"].choices = [("", "All countries")] + sorted(
            ((code, countries.name(code)) for code in codes), key=lambda choice: choice[1]
        )
        self.fields["category"].queryset = Category.objects.filter(status=Category.Status.APPROVED)
```

`crafts` is passed in (the visible crafts), so the choices only contain what that user can actually find.

## 12. Applying the filters, ignoring invalid values

```python
def filter_crafts(crafts, form):
    if not form.is_bound:
        return crafts
    form.is_valid()
    data = form.cleaned_data
    if data.get("q"):
        crafts = crafts.filter(name__icontains=data["q"])
    if data.get("country"):
        crafts = crafts.filter(country=data["country"])
    category = data.get("category")
    if category:
        if category.name == "Other":
            crafts = crafts.filter(Q(category=category) | Q(category__status=Category.Status.PENDING))
        else:
            crafts = crafts.filter(category=category)
    return crafts
```

`form.is_valid()` is called only to fill `cleaned_data`; its result doesn't matter here.

## 13. Pagination keeping the filters

```python
from django.core.paginator import Paginator

paginator = Paginator(crafts, 12)
page_obj = paginator.get_page(request.GET.get("page"))
params = request.GET.copy()
params.pop("page", None)
querystring = params.urlencode()
```

```html
<nav aria-label="Pages">
  <ul class="pagination">
    {% for number in page_obj.paginator.page_range %}
      <li class="page-item{% if number == page_obj.number %} active{% endif %}">
        <a class="page-link" href="?{{ querystring }}&page={{ number }}"
           {% if number == page_obj.number %}aria-current="page"{% endif %}>{{ number }}</a>
      </li>
    {% endfor %}
  </ul>
</nav>
```

`request.GET` can't be changed directly; `.copy()` gives an editable copy. `urlencode()` escapes the values, so a search text with `&` or spaces stays intact.

## 14. Passing the filters to the map

```js
fetch(mapElement.dataset.url + window.location.search, { headers: { Accept: "application/json" } })
```

`window.location.search` is the `?…` part of the current page's URL, or an empty string.

## 15. Bootstrap classes on form widgets

Django's widgets have no Bootstrap classes. Add them once in the form instead of in every template:

```python
for name, field in self.fields.items():
    css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
    field.widget.attrs["class"] = css
```
