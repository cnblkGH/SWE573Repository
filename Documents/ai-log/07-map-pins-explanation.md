# AI output 07: map data and pins (#22)

The AI assistant's explanations and code snippets for #22, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 7.

## 1. Why a separate JSON view

There are two ways to get the crafts onto the map:

- **put them in the page**, e.g. with `json_script` like the craft page does with its one location
- **load them separately** from a URL that returns JSON, with `fetch()` in the page's JavaScript

For one location the first is simplest. For the map, the second is better: the page loads fast and the pins follow, the same URL can later take filters (`?country=TR&category=3`) for #23 without reloading the page, and it's what TD-07 already decided. It can also be tested on its own: the test asks for the JSON and checks the data, without any HTML.

## 2. `JsonResponse`

`JsonResponse(data)` turns a Python dict into a JSON response with the right `Content-Type` (`application/json`).

Return a **dict** at the top level, e.g. `{"crafts": [...]}`, not a bare list. `JsonResponse` refuses a list unless you pass `safe=False`, and a dict leaves room to add things later (a total count, the active filters) without breaking the JavaScript that reads it.

## 3. What goes into the JSON

Only what the map and the popup need: id, name, the craft page's URL, category, country, the first photo's URL and alt text, and the location. Nothing else: no description, no author, no email, no hidden fields. A JSON endpoint is public: anyone can open it in the browser and read everything in it, so it's the same privacy question as the HTML.

That includes the location: **only `public_location()`**. A region-only craft must have the rounded coordinates in the JSON, never the exact ones, the same rule as on the craft page (NFR-06). Test it the same way: the exact numbers must appear nowhere in the response.

Use `get_absolute_url()` for the link, so the URL pattern lives in one place.

## 4. Visibility and queries

The same two rules as the craft page:

- fetch from `Craft.objects.visible_to(request.user)`, so hidden crafts aren't on the map (except for their owner and staff)
- `select_related("category")` and `prefetch_related("photos")`, otherwise every craft costs extra queries for its category and its photo. With 100 crafts that's 200 extra queries, and NFR-03 wants the map loaded in under 2 seconds with about 100 crafts

The query count test works like on the craft page: count for a few crafts, count for more, compare.

## 5. Loading the JSON in the page

`fetch(url)` asks for the JSON in the background and returns a promise:

1. check `response.ok` (a 500 or 404 still "succeeds" as a fetch, it just isn't OK)
2. `response.json()` to parse it
3. add the markers

Put the URL in the page with `{% url %}` (e.g. as a `data-` attribute on the map's `div`) instead of typing `/crafts/map-data/` into the JavaScript, so renaming the URL can't silently break the map.

Handle the two cases where there are no pins: **no crafts yet**, and **loading failed** (server error, no connection). In both cases show a short message over the map; an empty map without explanation looks broken.

## 6. Clustering

Leaflet.markercluster groups nearby markers into one circle with a number, and splits them up as you zoom in (NFR-04). It's a Leaflet plugin with two CSS files and one JS file, loaded after Leaflet itself. You add the markers to a `L.markerClusterGroup()` instead of the map, and then add that group to the map.

Pin the version in the URL like with Bootstrap. The plugin's current version is 1.5.3.

## 7. The popup and XSS

The popup shows text that users typed: the craft's name, the category, the alt text. If that text is put into the popup as an HTML string, e.g.

```js
marker.bindPopup("<b>" + craft.name + "</b>");
```

then a craft named `<img src=x onerror=alert(1)>` runs JavaScript in every visitor's browser. That's a **stored XSS** bug. Django escapes text in templates automatically, but JavaScript that builds HTML from strings has no such protection.

The safe way: build the popup from DOM elements and set the text with `textContent`, which always treats it as text, never as HTML. Attributes like `src`, `href` and `alt` set through properties (`img.src = ...`) are also safe from this. Leaflet's `bindPopup()` accepts a function that returns an element, so the popup is only built when it's opened.

To check it by hand: give a craft a name with HTML in it, like `<b>Test</b>`, and look at its popup. It must show the tags as text.

## 8. Accessibility

A map is hard to use without a mouse or a screen, so it shouldn't be the only way to reach the crafts; the list view in #23 is the accessible alternative. For the map itself:

- Leaflet markers can be focused with Tab and opened with Enter. Give each one a `title` (shown on hover) and `alt` (read for the marker image) with the craft's name, otherwise every marker is just "Marker".
- the status message (no crafts / failed) in an element with `role="status"`, so screen readers announce it
- the popup's image gets the photo's alt text; the "View craft" link has a clear text

## 9. Testing a JSON view

`response.json()` on the test client's response parses the JSON, so tests can check data instead of searching text:

- status 200 and `Content-Type: application/json`
- the keys of one craft are exactly the expected set (so nothing extra leaks in later)
- a hidden craft's id isn't in the list for a visitor, but is for its owner
- for region-only, the rounded values are there and the exact ones aren't anywhere in `response.content`
- the query count for 2 crafts equals the count for 10

The JavaScript (clusters, popups) is checked by hand in the browser.

# Part 2: snippets while building

## 10. The view

```python
from django.http import JsonResponse


def craft_map_data(request):
    crafts = (
        Craft.objects.visible_to(request.user)
        .select_related("category")
        .prefetch_related("photos")
    )
    data = []
    for craft in crafts:
        photos = list(craft.photos.all())  # uses the prefetch, already in order
        photo = photos[0] if photos else None
        data.append({
            "id": craft.pk,
            "name": craft.name,
            "url": craft.get_absolute_url(),
            "category": craft.category.name,
            "country": str(craft.country.name),
            "photo": photo.image.url if photo else None,
            "photo_alt": photo.alt_text if photo else "",
            "location": craft.public_location(),
        })
    return JsonResponse({"crafts": data})
```

`craft.photos.first()` would look nicer but ignores the prefetch and runs a new query per craft; `list(craft.photos.all())[0]` uses the prefetched rows.

`str()` around the country name: django-countries can return a lazy translation object, and `str()` makes sure it's plain text.

## 11. Loading, clustering and the empty / error message

```html
<div class="map-wrapper">
  <div id="map" data-url="{% url 'craft_map_data' %}"></div>
  <div id="map-status" class="map-status" role="status" hidden></div>
</div>
```

```js
const mapElement = document.getElementById("map");
const statusElement = document.getElementById("map-status");

function showStatus(text) {
  statusElement.textContent = text;
  statusElement.hidden = false;
}

const map = L.map(mapElement).setView([20, 0], 2);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);

fetch(mapElement.dataset.url, { headers: { Accept: "application/json" } })
  .then((response) => {
    if (!response.ok) throw new Error(response.status);
    return response.json();
  })
  .then((data) => {
    if (data.crafts.length === 0) {
      showStatus("No crafts on the map yet.");
      return;
    }
    const cluster = L.markerClusterGroup();
    data.crafts.forEach((craft) => {
      const marker = L.marker([craft.location.latitude, craft.location.longitude], {
        title: craft.name,
        alt: craft.name,
      });
      marker.bindPopup(() => buildPopup(craft));
      cluster.addLayer(marker);
    });
    map.addLayer(cluster);
  })
  .catch(() => showStatus("The crafts couldn't be loaded. Please try again later."));
```

Leaflet's `title` and `alt` options set attributes on the marker element, so they're safe for user text too.

## 12. Building the popup safely

```js
function buildPopup(craft) {
  const box = document.createElement("div");

  if (craft.photo) {
    const img = document.createElement("img");
    img.src = craft.photo;
    img.alt = craft.photo_alt;
    box.appendChild(img);
  }

  const title = document.createElement("strong");
  title.textContent = craft.name;
  box.appendChild(title);

  const details = document.createElement("div");
  details.textContent = craft.country + " · " + craft.category;
  box.appendChild(details);

  const link = document.createElement("a");
  link.href = craft.url;
  link.textContent = "View craft";
  box.appendChild(link);

  return box;
}
```

No `innerHTML` anywhere: every piece of user text goes through `textContent` or a property.

## 13. The status message over the map

```css
.map-wrapper {
  position: relative;
}

.map-status {
  position: absolute;
  top: 1rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 1100;            /* above Leaflet's panes and controls */
  padding: .5rem 1rem;
  background: #fff;
  border-radius: .25rem;
}
```

Leaflet's map panes use z-indexes up to 700 (popups) and its controls (zoom buttons, attribution) 1000, so the message needs a higher one to show above all of them.

## 14. Testing the JSON

```python
def test_map_data_fields(self):
    response = self.client.get(reverse("craft_map_data"))
    self.assertEqual(response.status_code, 200)
    self.assertEqual(response["Content-Type"], "application/json")
    craft = response.json()["crafts"][0]
    self.assertEqual(
        set(craft),
        {"id", "name", "url", "category", "country", "photo", "photo_alt", "location"},
    )
```
