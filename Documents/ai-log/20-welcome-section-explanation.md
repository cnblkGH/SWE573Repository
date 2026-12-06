# AI output 20: welcome section on the home page (#38)

The AI assistant's explanations and code snippets for #38, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 20.

# Part 1: what the issue needs

## 1. What the section says

A first-time visitor lands on a full-screen map with a filter bar and nothing that says what the site is. A band above the filters fixes that:

- a heading and two sentences about the site
- live counts: crafts, countries and contributors
- "How it works" in four steps: explore, narrow it down, open a craft, join in
- the last step depends on who is looking: visitors get a link to register, logged-in users a link to add a craft

On narrow screens the steps shrink to one line, so the map isn't pushed off the screen.

## 2. The counts

One `aggregate()` in the `home` view: `Count("pk")`, `Count("country", distinct=True)`, `Count("author", distinct=True)`. Count only crafts that aren't hidden, not `visible_to(user)`: the number has to be the same for everyone and match what visitors can find. With no public crafts, leave the line out. Use `pluralize` (and `pluralize:"y,ies"` for country).

## 3. Hiding it without a flash

If "Hide" only stored the choice in the browser and a script hid the band, the band would show for a moment on every visit before the script runs. Instead:

- "Hide" sets a cookie, `intro_hidden=1`, for a year, `SameSite=Lax`, and `Secure` when the page is on HTTPS
- the `home` view reads the cookie and renders the band with the `hidden` attribute, so it never shows
- "What is this site?" next to the Map/List switch is shown only while the band is hidden; it clears the cookie and shows the band again
- after either button, `map.invalidateSize()`, because Leaflet doesn't notice that its box changed size
- focus moves to the button that appears (or the heading), for keyboard users

The cookie holds only that choice, nothing about the user, so it needs no consent banner. Bootstrap's `[hidden] { display: none !important; }` keeps hidden buttons hidden even with `.btn`.

## 4. Tests

- a new visitor sees the band, the show button is hidden
- the counts: hidden crafts left out, singular forms, no line without public crafts
- visitors get the register link, logged-in users the add-a-craft link
- the cookie hides the band and shows the button; another value doesn't
- the list page has no band

# Part 2: snippets

## The view

```python
INTRO_COOKIE = "intro_hidden"


def home(request):
    form, _ = filtered_crafts(request)
    totals = Craft.objects.filter(is_hidden=False).aggregate(
        crafts=Count("pk"),
        countries=Count("country", distinct=True),
        contributors=Count("author", distinct=True),
    )
    return render(request, "craft1/home.html", {
        "form": form,
        "querystring": querystring_without_page(request),
        "totals": totals,
        "intro_cookie": INTRO_COOKIE,
        "intro_hidden": request.COOKIES.get(INTRO_COOKIE) == "1",
    })
```

## The script

```javascript
function setIntroHidden(hidden) {
    intro.hidden = hidden;
    showIntroButton.hidden = !hidden;
    const value = hidden ? "1; max-age=31536000" : "; max-age=0";
    const secure = window.location.protocol === "https:" ? "; Secure" : "";
    document.cookie = intro.dataset.cookie + "=" + value + "; path=/; SameSite=Lax" + secure;
    map.invalidateSize();
}
```
