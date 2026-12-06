# AI output 37: search this map area (#55)

The AI assistant's explanations and code snippets for #55, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 37.

# Part 1: what the issue needs

## 1. Only the visible area

The feedback asked for search by location. In scope is the area the visitor has on the map; "near me" (the browser's location) and searching by place name are out of scope.

## 2. The privacy problem

Region-only crafts are shown at a rounded point (one decimal, about 10 km) so the exact place never leaves the server (NFR-06). An area filter on `latitude` and `longitude` would undo this: someone could draw a box, see whether the craft is still in it, and halve the box again and again until it is a few metres wide around the real place. The filter must only ever look at the point everybody can already see.

## 3. Stored public coordinates

Each craft gets `public_latitude` and `public_longitude`, set in `Craft.save()` by the same rule as `public_location()`: the exact point for exact crafts, the rounded point for region-only ones. They change whenever the location or the precision changes, also with `save(update_fields=...)`. A migration fills them for existing crafts, and an index makes the area filter fast.

## 4. The filter

The shared filter form gets a hidden `bbox` field: "south,west,north,east". It must be four numbers inside the map with the south below the north; otherwise it is ignored and the other filters still apply. When west is greater than east, the box crosses the date line (for example from Fiji to Samoa), and the longitude condition becomes "east of west or west of east". The map data and the list use the same form, so they always agree, also with the search, the material and the other filters.

## 5. On the map and the list

- After the map is moved or zoomed, a "Search this area" button appears in the middle of the toolbar above the map, not on the map itself, so it doesn't cover pins. It reloads the page with the map's bounds as `bbox` (rounded to four decimals, the longitudes brought back into −180…180), keeping the other filters. If the view is wider than the whole world, the area is dropped instead.
- With an area, the map opens on that area.
- The area is a hidden field of the filter form, so "Apply" keeps it and "Clear" removes it; the Map/List switch keeps it too.
- The page says "Only crafts in the chosen map area." with a "Show all areas" link that keeps the other filters.

## 6. Tests

The stored points for exact and region crafts and after an edit, the migration, the area on the map and the list, the privacy case, the area with other filters, the date line, broken areas, the list keeping and dropping the area, and the button on the map page.

# Part 2: snippets

## One rule for the public point

```python
def public_point(latitude, longitude, precision):
    if latitude is None or longitude is None:
        return None, None
    latitude = Decimal(str(latitude))
    longitude = Decimal(str(longitude))
    if precision == "region":
        latitude = latitude.quantize(REGION_STEP, rounding=ROUND_HALF_UP)
        longitude = longitude.quantize(REGION_STEP, rounding=ROUND_HALF_UP)
    return latitude, longitude
```

## The area

```python
def in_area(south, west, north, east):
    rows = Q(public_latitude__gte=south, public_latitude__lte=north)
    if west <= east:
        return rows & Q(public_longitude__gte=west, public_longitude__lte=east)
    return rows & (Q(public_longitude__gte=west) | Q(public_longitude__lte=east))
```

## The button

```js
map.on("dragend zoomend", () => {
    searchArea.hidden = false;
});
searchArea.addEventListener("click", () => {
    const bounds = map.getBounds();
    const next = new URLSearchParams(window.location.search);
    next.delete("page");
    if (bounds.getEast() - bounds.getWest() >= 360) {
        next.delete("bbox");
    } else {
        const south = Math.max(-90, bounds.getSouth());
        const north = Math.min(90, bounds.getNorth());
        next.set("bbox", [south, wrap(bounds.getWest()), north, wrap(bounds.getEast())].map(round).join(","));
    }
    window.location.search = next.toString();
});
```
