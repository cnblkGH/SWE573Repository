# Wireframes

For issue #12. Simple low-fidelity wireframes, only for the three pages with real layout decisions. Login, register and the search list are standard pages and don't need one. Subject to potential change.

## 1. Home / map

UC-01, UC-02

![Home / map](home_map.png)

- The map takes the whole page, search is in the header.
- Filters are a row above the map. Map / List switches to a list of results.
- Clicking a pin opens a small popup with a photo, the name and the country, and a link to the craft page.
- Pins close together are grouped (NFR-04).

## 2. Craft page

UC-03

![Craft page](craft_page.png)

- Photos on the left, a small map and the key facts on the right, the long text sections below.
- Region-only crafts show the region on the map, not the exact point (NFR-06).
- A user sees either Edit / Delete (own craft) or Report (someone else's craft), not all three.

## 3. Add / edit craft

UC-06, UC-07

![Add / edit craft](add_edit_form.png)

- Text fields on the left, location and photos on the right.
- The location is picked by clicking on the map, with the exact / region-only choice right under it.
- "Suggest new" next to the category turns it into a text box.
- The same form is used for editing.

## Not covered

- Mobile layouts and error states.
- Admin pages (the Django admin is used).
