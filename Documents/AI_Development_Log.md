# AI-Assisted Development Log

How an AI assistant was used during development, and what I changed before using its code. Each raw AI reply is saved unchanged in [ai-log/](ai-log/); the code in the repo is my adapted version. Every entry says what was used as is, what was changed and why, what was rejected, and how it was checked.

## Entry 1: craft models and admin (#15)

- **Issue / branch:** #15 / `15-craft-models`
- **Asked for:** `models.py` and `admin.py` for Category, Material, Craft, Photo and Source, with the fields from DataModel.md, plus `Craft.public_location()` (rounded for region-only) and a `visible_to(user)` queryset method. I described the fields myself and left out the rules I'd already decided in the docs, to add them myself.
- **AI output:** [ai-log/01-models-raw.md](ai-log/01-models-raw.md): both files and a list of notes.

### Used as is

- All model fields, types, `on_delete` choices and `TextChoices`. They match DataModel.md.
- `public_location()` with `Decimal.quantize` rounding.
- `photo_upload_path()` (`crafts/<craft id>/<random>.<ext>`). It already matched Architecture.md.
- The `Source` check constraint and its `clean()`.
- `admin.py`: the inlines, fieldsets, filters and `save_model()` setting the author. I also adopted the note that `CheckConstraint` takes `condition=` in Django 6.

### Changed

| What | Why |
| --- | --- |
| `Material.save()` lowercased names; `Category.name` had `unique=True` | Names should keep the case people type ("Wool", not "wool"), but "Wool" and "wool" still mustn't both exist. Replaced with `UniqueConstraint(Lower("name"))` on both. As a model constraint it's also checked by the admin form, so the admin shows a normal error instead of the database error the AI's own notes warned about. `save()` now only strips spaces. |
| `visible_to()` gave staff no extra access | Staff need to see hidden crafts to moderate them, and later views will use this method, not only the admin. Staff now see everything. |
| `public_location()` returned only coordinates and region name | Added `"precision"`, because the craft page draws a circle for region-only and a pin for exact (wireframe 2). Without it the template would have to read `location_precision` itself. |
| Latitude/longitude only had validators | Validators only run in forms. Added database `CheckConstraint`s for the ranges, so scripts or the shell can't save a point outside the map either. |
| No indexes | Added indexes on `latitude, longitude` and on `is_hidden`, since the map and `visible_to()` query on them all the time. |
| No cleanup of photo files | Added a `post_delete` signal on Photo that calls `image.delete(save=False)`. It also runs when a craft is deleted, because its photos cascade. It uses the storage API, not `os.remove`, as the Photos rules in Architecture.md require (TD-08). |
| No `alt_text` on Photo | Added an optional `alt_text` (shown in the admin inline). It will be required in the craft form. See "Rejected" for the AI's reason. |
| `MaterialAdmin` had no `list_display` | Added `list_display = ["name"]`. A small thing. |
| `Photo.__str__` was `"Photo {order} of {craft}"` | Found during the admin check: the delete confirmation page listed two photos of the same craft both as "Photo 0 of a", since `order` defaults to 0. Changed it to just the file name, which is unique and shows which file it is. (I first tried `"Photo of {craft} ({file name})"`, but the admin already shows "Photo:" and the craft around it, so it was repeated.) Numbering the photos properly belongs to the photo upload form. |

### Rejected

- **The reason the AI gave for adding `alt_text`.** It said the US-06 acceptance criteria require alt text but that is incorrect. US-06 is about showing the contributor and sources, and alt text isn't in any of the docs. I added the field anyway, for accessibility, but not because of US-06. 
- **Its suggestion to add a case-insensitive check to the form later.** Not needed: the database constraint covers it, in the admin as well ("Changed").

### Added

- `config/settings.py`: `django_countries` in `INSTALLED_APPS`, `MEDIA_URL` and `MEDIA_ROOT`.
- `config/urls.py`: serving uploaded photos when `DEBUG` is on.
- `craft1/migrations/0002_starter_categories.py`: the 8 starter categories, created as approved with `get_or_create`, so running it twice is safe.
- `craft1/tests.py`: 14 tests.
  - `public_location()`: exact, region-only, the exact point never being returned, negative coordinates.
  - `visible_to()`: anonymous user, another user, the owner, staff.
  - A deleted user's crafts being kept.
  - Case-insensitive unique names.
  - The `Source` constraint.

### Checked by

- [x] `python manage.py makemigrations craft1`, then `migrate`
- [x] `python manage.py test craft1`: all tests pass
- [x] Admin: add 3–4 crafts (one region-only, one hidden), including photos and sources; try adding "wool" when "Wool" exists; delete a craft and check that its photo files are gone from `media/`

Notes from the admin check:

## Entry 2: parts and attributes (#17)

- **Issue / branch:** #17 / `17-parts-attributes`
- **Asked for:** the `CraftPart` model, the `attributes` JSONField with validation in `Craft.clean()`, a `with_material()` queryset method that also looks in parts, and the admin changes. Only the changed parts, since the files already exist.
- **AI output:** [ai-log/02-parts-attributes-raw.md](ai-log/02-parts-attributes-raw.md): code snippets for models.py and admin.py, and notes.

### Used as is

- `with_material()` with `.distinct()`.
- The `attributes` field (`default=dict, blank=True`) and the three limit constants.
- `CraftPart`'s fields, ordering and `related_name`s (`parts`, `craft_parts`).
- The admin inline with `autocomplete_fields`, the inline order, and `attributes` in the "Details" fieldset.

### Changed

| What | Why |
| --- | --- |
| No rule against two parts with the same name on one craft | Added a `UniqueConstraint(Lower("name"), "craft")` with a readable error message, same idea as the material and category names in #15. "Handle" and "handle" on the same knife are rejected; the same name on another craft is fine. |
| `CraftPart.__str__` was `"{name} ({craft})"` | Changed to just the name, for the same reason as `Photo.__str__` in entry 1: the admin already shows which craft it belongs to. |
| In `clean()`, a value that wasn't text skipped the checks on its name (`continue`) | Reordered the checks so the name is always checked, then the value. With the original, `{"": 36}` only reported the value error, and the empty name came up only after fixing that. |
| The comments | Rewrote the comment examples to match this project ("Knots per cm²", "steel blade and a walnut handle") and added why `distinct()` is needed. |


### Added

- `craft1/tests.py`: 13 new tests (27 in total).
  - Attribute validation: valid and empty attributes, a list, a number value, a nested object, an empty name or value, too long, too many.
  - Part names: unique per craft ignoring case, allowed on different crafts.
  - `with_material()`: finds a material that is only in a part, returns a craft once even when two parts match, and doesn't return crafts without the material.
- The tests call `full_clean()`, since `clean()` doesn't run on a plain `save()` (the AI's note was right about that).

### Checked by

- [x] `python manage.py makemigrations craft1` (0003), then `migrate`
- [x] `python manage.py test craft1`: all tests pass
- [x] Admin: a craft with two parts (each with materials) and attributes; trying "Handle" and "handle" on the same craft; save attributes as a list or with a number value and check the error is shown in the form

## Entry 3: colours (#18)

- **Issue / branch:** #18 / `18-colours`
- **Asked for:** a `Color` model (name, hex, order), an optional `colors` ManyToMany on Craft, a data migration with the 14 starter colours (with hex values chosen by the AI), and the admin changes. Only the changed parts.
- **AI output:** [ai-log/03-colours-raw.md](ai-log/03-colours-raw.md): the model, a seed migration (`0005_seed_colors.py`), admin code, and notes.

### Used as is

- The hex field with a lowercase `RegexValidator` (readable form error) and a matching `CheckConstraint` (stops bad values that skip forms). I moved the pattern into one `HEX_COLOR` constant so the two can't drift apart.
- `Craft.colors` (`blank=True`, `related_name="crafts"`).
- The hex values for the 14 colours, including the placeholder for multicolour.
- The seed migration's structure: `apps.get_model()` instead of importing the model, a reverse function, and a dependency on `0004_color_craft_colors`, which is the name `makemigrations` gives the schema migration.
- The admin: `colors` in `filter_horizontal` and in "Details", and `ColorAdmin` with a swatch column and `list_editable` order.

### Changed

| What | Why |
| --- | --- |
| `name` used `unique=True` | Replaced with `UniqueConstraint(Lower("name"))` and a readable message, like Category, Material and the part names. Otherwise "Red" and "red" could both exist. |
| Colour names in lowercase ("red", "grey") | Capitalised ("Red", "Grey", "Multicolour"), like the starter categories, since the names are shown to users. I kept the British spelling, which matches the rest of the user-facing text ("colours"); the code uses `Color` like Django does. |
| The seed used `update_or_create` | Changed to `get_or_create`. With `update_or_create`, running the migration again would overwrite a hex or order that an admin had changed. The issue asked for `get_or_create`, same as the category seed. |-->This change was later suggested by the AI agent, I decided to follow suit. 



### Added

- `colors` in the craft list's filter sidebar in the admin. Neither I nor the AI thought of it at first; I noticed it was missing during the admin check.
- `craft1/tests.py`: 7 new tests (34 in total).
  - The 14 starter colours exist, starting with Red and ending with Multicolour.
  - Colour names are unique ignoring case.
  - Bad hex values are rejected by the database (`red`, `#12345`, `#GGGGGG`, and upper-case `#FF0000`) and give a form error.
  - A craft can have no colours.
  - Filtering by colour returns each craft once.
  - Deleting a craft keeps its colours.

### Checked by

- [x] `python manage.py makemigrations craft1` (0004), add the seed (0005), then `migrate`
- [x] `python manage.py test craft1`: all tests pass
- [x] Admin: the colour list shows 14 swatches in order; a craft saved with no colours and with several; adding "red" when "Red" exists; a hex like `#FF0000` or `red` shows the form error


### Note

- While using AI to generate the main components of the code and then reviewing and applying it speeds up the development process significantly, this can be even further improved by better prompting and using either the same agent or a different one to review the output itself. 

## Entry 4: stories and reports (#19)

- **Issue / branch:** #19 / `19-stories-reports`
- **Asked for:** `CraftStory` in craft1 (fields, one story per user per craft, `visible_to()` with the same rule as crafts) and `Report` in a new `moderation` app (craft or story, reason, status, exactly one target, one open report per user per target, a `target` property), plus the admin for both. This time I put the constraints in the prompt, since they were the hard part, and compared the AI's version with what I had planned.
- **AI output:** [ai-log/04-stories-reports-raw.md](ai-log/04-stories-reports-raw.md): the story model and queryset, complete `models.py` and `admin.py` for moderation, and notes.

### Used as is

- The constraints, which match my plan:
  - The check constraint for exactly one target.
  - The two conditional unique constraints for one open report per user per craft or story.
  - The extra `craft__isnull=False` / `story__isnull=False` in their conditions. They aren't needed for correctness, since PostgreSQL never treats two NULLs as equal, but they make the intent clear and keep the indexes small.
- `Report`: fields, choices, the `target` property and `clean()`, the `related_name="reports_made"` for the reporter (so it isn't confused with `craft.reports`), and the whole `ReportAdmin` including `select_related`.
- `CraftStory`'s fields and its admin.
- Two decisions from the AI's notes:
  - The one-story rule also counts hidden stories, so the author edits a hidden story instead of writing a second one.
  - `CraftStory.visible_to()` only looks at the story itself. That's enough while stories are only shown on the craft page, which already hides hidden crafts. Both are written as comments in the code.

### Changed

| What | Why |
| --- | --- |
| A separate `CraftStoryQuerySet` that copied `CraftQuerySet.visible_to()` | Moved the rule into one `VisibleToQuerySet` base class. `CraftQuerySet` extends it (and keeps `with_material()`); stories use it directly. Same rule in one place. The AI's own note suggested this as an option. |
| `CraftStory.__str__` was `"Story by {author} on {craft}"` | Changed to `"{author} on {craft}"`, because the report admin already writes "Story: ..." in front of it. Same lesson as `Photo.__str__` in entry 1. |
| No length limit on the story text | Added `MAX_LENGTH = 3000`. `max_length` on a `TextField` only limits the form widget, so I also added a `MaxLengthValidator`, which makes `full_clean()` (and the admin) check it. I found this out when writing the test for it. |
| No readable messages on the unique constraints | Added `violation_error_message`s ("You already wrote a story about this craft.", "You already reported this craft/story.") so forms show them as normal errors. |
| The AI's note about my `CraftQuerySet` having no staff rule | Not true anymore, since I added it in entry 1. The two querysets now share one rule anyway. |


### Added

- The `moderation` app files that `startapp` would create (`__init__.py`, `apps.py`, `views.py`, `migrations/__init__.py`), and `moderation` in `INSTALLED_APPS`.
- `craft1/tests.py`: 5 story tests (39 in total in craft1).
  - One story per user per craft.
  - Different users can write about the same craft.
  - Hidden stories are visible only to the author and staff.
  - Deleting the author deletes their stories.
  - A too-long story gives a form error.
- `moderation/tests.py`: 12 report tests.
  - Targets: a craft, a story, both (rejected), neither (rejected, also as a form error).
  - One open report: a second open report on the same craft or story is rejected; reporting again after the first is resolved is allowed; reporting a craft and its story is allowed; another user can report the same craft.
  - Deleting: deleting the reporter deletes their reports; deleting a craft deletes its stories and the reports on both.
- Ticked the "Checked by" boxes of entry 3, which had been left unticked in the #18 commit.

### Checked by

- [x] `python manage.py makemigrations craft1 moderation`, then `migrate`
- [x] `python manage.py test`: all tests pass (craft1 and moderation)
- [x] Admin: write a story, try a second story on the same craft; report a craft and a story; try a second open report; resolve it and report again; check that the Reports list shows "Craft: ..." / "Story: ..."

### Note 
- In this entry, the changes and additions were done with another AI assistant and the admin check by me. Although the result came much quicker and was accurate in the end, I was more removed from the process. For the next entries, I will involve the AI more in the "understanding" process and less in the "implementation" process.

## Entry 5: frontend base (#20)

- **Issue / branch:** #20 / `20-frontend-base`
- **How the AI was used:** throughout the issue, in small steps instead of one big block of code. It explained what #20 needs (base template, Bootstrap from a CDN, theming, crispy-forms, layout, accessibility, testing), and while building I went back to it for short snippets and checks (the navbar, colour overrides, contrast, focus styles, placeholders, the map layout).
- **AI output:** [ai-log/05-frontend-base-explanation.md](ai-log/05-frontend-base-explanation.md): the explanations (part 1) and the snippets (part 2).

### Key points from the explanations

- A base template has three layers: the head (charset, **viewport tag**, title, Bootstrap CSS then our CSS), the page frame (header, messages, `main`, footer) and the scripts at the end. Pages change it only through a few blocks: `title`, `extra_head`, `content`, `extra_js`.
- My old `home.html` had **no viewport tag** (phones would show a shrunk desktop page, against NFR-01) and **no `lang`**.
- `base.html` goes in a project-level `templates/` folder, because every app extends it.
- **Subresource Integrity:** the `integrity` hash makes the browser refuse a CDN file that was changed. It only matches one exact version, so the version is pinned and the hash is copied from getbootstrap.com, not from memory.
- Bootstrap 5.3 can be themed with CSS variables, but **`--bs-primary` doesn't recolour `.btn-primary`**: buttons have their own variables, including active and disabled states.
- Contrast: AA needs 4.5:1 for normal text and 3:1 for large text and outlines. Check the pairs that are actually used together.
- The map's `calc(100vh - 70px)` was a guess that breaks with a different header. A flex column layout (`min-vh-100`, `flex-grow-1`) needs no number; a `min-height` keeps the map usable on short screens.
- Accessibility basics belong in the base template: `lang`, a skip link, landmarks, labels on inputs (not just placeholders), `aria-label` on icon buttons, visible `:focus-visible`, `role="alert"` on messages, one `h1` per page.
- crispy-forms only needs setting up now; it renders forms with labels and errors from #25 on.
- Templates are tested with the test client (`assertTemplateUsed`, `assertContains`); the look itself is checked by hand (phone width, axe).

### What was implemented

| File | What |
| --- | --- |
| `templates/base.html` | New. `lang="en"`, viewport tag, the four blocks, **Bootstrap 5.3.9** CSS and bundle JS from jsDelivr with `integrity` hashes, a skip link, a navbar that collapses below 992 px, a search box with a hidden label (submits `q` to the home page until #23), "Add craft" and "Log in" as disabled placeholders (#25, #24), messages as Bootstrap alerts (`error` → `danger`), `<main id="content">`, footer. |
| `craft1/templates/craft1/home.html` | Extends `base.html`. Leaflet only in `extra_head` / `extra_js`, the map fills `main` with `flex-grow-1`, a visually hidden `h1`. |
| `craft1/static/craft1/style.css` | Rewritten. The palette as CSS variables (brown, dark brown, terracotta, gold for focus, cream, sand, ink, muted), Bootstrap's body, link and primary variables pointing at it, `.btn-primary` overridden for all states. System font stack, Georgia for headings. Skip link and gold `:focus-visible` outline. Map `min-height: 400px`. Shared pieces for later pages: craft card, colour swatch (Multicolour as a colour wheel), material tag, hidden banner. |
| `config/settings.py` | `TEMPLATES["DIRS"]` with `templates/`; `crispy_forms` and `crispy_bootstrap5` in `INSTALLED_APPS`; `CRISPY_ALLOWED_TEMPLATE_PACKS` and `CRISPY_TEMPLATE_PACK`. |
| `craft1/tests.py` | 4 home page tests (43 in craft1): both templates used; `lang`, viewport tag, skip link, `main`, search label present; Bootstrap 5.3.9 with two integrity hashes; text typed into the search box is escaped. |
| `Documents/StyleGuide.md` | New. Palette with an AA contrast table (all pairs pass, lowest 5.3:1), fonts, layout, shared pieces, accessibility rules. |
| Issue #20 | TD-09 (Bootstrap 5 from a CDN) written there; it goes into the final SRS. |

### Checked by

- [x] `pip install django-crispy-forms crispy-bootstrap5`, then update requirements.txt
- [x] `python manage.py test`: all tests pass
- [x] The home page looks right: brown header, map filling the rest, footer at the bottom
- [x] Phone width (browser device toolbar): the menu button appears and opens the menu, nothing scrolls sideways
- [x] Keyboard: Tab shows the skip link first, focus is visible everywhere
- [x] The browser console shows no errors (a wrong integrity hash would show here)
- [x] axe browser extension on the home page: no serious issues

## Entry 6: craft page (#21)

- **Issue / branch:** #21 / `21-craft-page`
- **How the AI was used:** throughout the issue, in small steps. First an explanation of how a detail page, its permissions, its queries and its tests should be structured; then short snippets while building (the view, the map script, the photo switcher, attributes and colours in the template, counting queries in a test).
- **AI output:** [ai-log/06-craft-page-explanation.md](ai-log/06-craft-page-explanation.md)

### Key points from the explanations

- A detail page is a URL with `<int:pk>`, a view with `get_object_or_404()` and a template. `get_absolute_url()` on the model lets every other page link to it.
- Hidden crafts: fetch through `Craft.objects.visible_to(request.user)`, so a hidden craft is a **404** for everyone but its owner and staff. A 404 is better than a 403, which would confirm the craft exists.
- **N+1 queries:** looping over relations in the template runs a query per relation, and per part for its materials. `select_related` (foreign keys from the craft) and `prefetch_related` (everything with several rows) keep the number of queries fixed, which can be tested by comparing a small craft with a big one.
- Privacy: only `public_location()` may reach the page, never `latitude` / `longitude`, not even in hidden fields, since "View source" shows everything. `json_script` passes it to JavaScript safely.
- Region-only crafts get a circle and the region name on the map, exact ones a marker.
- Leave out empty fields; `linebreaksbr` for user text; `rel="nofollow noopener"` on user-typed links.
- Accessibility: the craft name is the one `h1`, sections are `h2`, thumbnails are buttons with a label, swatches always with the colour's name, and the map never holds information that isn't also in the text.
- Tests should check rules, not HTML details: 200 / 404 for the different users, the exact point missing from the HTML, the query count, the deleted-user case.

### What was implemented

| File | What |
| --- | --- |
| `craft1/views.py` | `craft_detail`: loads through `visible_to()` with `select_related` / `prefetch_related`, 404 if missing or hidden; passes `public_location()`, the photos, the stories and whether the viewer is the owner. |
| `craft1/urls.py` | `crafts/<int:pk>/` as `craft_detail`. |
| `craft1/models.py` | `Craft.get_absolute_url()` (no migration needed). |
| `craft1/templates/craft1/craft_detail.html` | New, following wireframe 2: hidden banner; name, category, country; Edit / Delete (owner) or Report (logged in) as disabled placeholders; main photo with caption and thumbnail buttons; small map (marker or circle) from `json_script`; facts (maker, added by or "deleted user", date, technique, tools, size, year); materials and parts as tags; colour swatches with names; attributes table; description, how it was made, culture; sources; stories with author and date, and a "Write a story" placeholder. Empty fields are left out. |
| `craft1/static/craft1/style.css` | Main photo, thumbnails, map height, facts list. |
| `craft1/tests.py` | 9 craft page tests (52 in craft1): details shown, URL, missing → 404, hidden → 404 for visitors and other users, banner for owner and staff, region-only never contains the exact point, deleted user, Edit vs Report buttons, query count fixed. |

### Bug found during the checks: hidden stories were shown

After the first commit, the manual check "Hidden story: not shown in a private window" failed. A story marked as hidden in the admin still appeared on the craft page for a visitor.

**Cause:** the craft went through `visible_to()`, but its stories didn't. `prefetch_related("stories__author")` loads every story of the craft, and the view passed `craft.stories.all()` to the template. The acceptance criteria said hidden stories must not be shown, but none of the 9 tests created a hidden story, so the tests passed.

**Key points from the explanation** (part 3 of the AI output):
- A `Prefetch("stories", queryset=CraftStory.objects.visible_to(request.user)...)` filters the related rows inside the same single query, so the query count stays fixed.
- `to_attr="visible_stories"` stores the result under a name that makes clear the list is filtered, instead of hiding a filtered list behind `craft.stories.all()`.
- The author and staff still see a hidden story, so it needs a "Hidden by admin" note, like the craft's banner.
- Check other relations on the page for the same problem: only stories have their own `is_hidden`.

**What was changed:**

| File | What |
| --- | --- |
| `craft1/views.py` | Stories are prefetched with `Prefetch(..., queryset=CraftStory.objects.visible_to(request.user).select_related("author"), to_attr="visible_stories")`; the template gets `craft.visible_stories`. |
| `craft1/templates/craft1/craft_detail.html` | A hidden story shows a "Hidden by admin" note with the reason (only its author and staff can see it). |
| `craft1/tests.py` | 4 new tests (56 in craft1): a visitor sees only the visible story; another user (even the craft's owner) doesn't see the hidden one; its author sees it with the reason; staff see it. The query count test still passes with the filtered prefetch. |

**Lesson:** every acceptance criterion should have a test before the first commit. I wrote tests for the craft's visibility but not for the stories', because I thought of stories as part of the craft.

### Checked by

- [x] `python manage.py test`: all tests pass (first commit)
- [x] A craft in the admin with photos, materials, a part, colours (incl. Multicolour), attributes, sources and a story: its page shows all of them, and "View on site" in the admin opens it
- [x] A region-only craft: circle and region name on the map; "View source" doesn't contain its exact coordinates
- [x] Hidden craft: 404 in a private window, banner when logged in as its owner
- [ ] ~~Hidden story: not shown in a private window~~: **failed**, see the bug section above
- [x] Phone width, keyboard (thumbnails), console without errors, axe without serious issues

After the fix:

- [x] `python manage.py test`: all tests pass
- [x] Hidden story: not shown in a private window; shown with the "Hidden by admin" note when logged in as its author

## Entry 7: map data and pins (#22)

- **Issue / branch:** #22 / `22-map-pins`
- **How the AI was used:** throughout the issue, in small steps: first how a JSON endpoint for the map should work and what risks it has, then snippets while building (the view, loading and clustering, the popup, the status message, a JSON test).
- **AI output:** [ai-log/07-map-pins-explanation.md](ai-log/07-map-pins-explanation.md)

### Key points from the explanations

- A separate JSON view (TD-07) instead of putting all crafts in the page: the page loads fast, the same URL can take filters in #23, and it can be tested without HTML.
- `JsonResponse` with a **dict** at the top (`{"crafts": [...]}`), not a bare list: it needs no `safe=False` and leaves room to add more later.
- A JSON endpoint is as public as a page. Only the fields the popup needs, and the location **only from `public_location()`** (NFR-06).
- Same rules as the craft page: `visible_to()` for hidden crafts, `select_related` / `prefetch_related` so 100 crafts don't mean 200 extra queries (NFR-03). `craft.photos.first()` would ignore the prefetch; `list(craft.photos.all())[0]` uses it.
- `fetch()` succeeds even on a 404 or 500, so check `response.ok`. The URL comes from `{% url %}` in a `data-` attribute, not typed into the JavaScript.
- Show a message for "no crafts yet" and "couldn't be loaded"; an empty map with no explanation looks broken.
- Leaflet.markercluster for NFR-04, version pinned like Bootstrap.
- **Stored XSS:** building the popup as an HTML string from the craft's name would let a name like `<img onerror=...>` run code in every visitor's browser. The popup is built from DOM elements with `textContent` instead; Leaflet's `bindPopup()` takes a function that returns an element.
- Markers get `title` and `alt` with the craft's name; the status message has `role="status"`. The map isn't the only way to reach crafts: the list view in #23 is the accessible alternative.
- JSON views are tested with `response.json()`: the exact set of keys, hidden crafts missing, exact coordinates absent, query count.
- The status message needs a z-index above Leaflet's panes (up to 700) and controls (1000).

### What was implemented

| File | What |
| --- | --- |
| `craft1/views.py` | `craft_map_data`: crafts through `visible_to()` with `select_related("category")` and `prefetch_related("photos")`; returns `{"crafts": [...]}` with id, name, URL, category, country, first photo and its alt text, and `public_location()`. |
| `craft1/urls.py` | `crafts/map-data/` as `craft_map_data` (before `crafts/<int:pk>/`). |
| `craft1/templates/craft1/home.html` | Leaflet.markercluster 1.5.3 (2 CSS files, 1 JS file); the map gets its URL from `data-url`; fetches the JSON, checks `response.ok`, adds markers with `title` / `alt` to a cluster group; popups built from DOM elements with `textContent` (photo, name, country · category, region for region-only, "View craft" link); status message for no crafts and for errors. |
| `craft1/static/craft1/style.css` | Map wrapper, status message (z-index 1100), popup layout. |
| `craft1/tests.py` | 7 map data tests (63 in craft1): JSON with exactly the needed fields and values, craft without a photo, hidden craft only for its owner, region-only rounded and exact values absent from the response, empty list, query count fixed for 2 vs 10 crafts, home page loads the data URL and the clustering plugin. |

### Checked by

- [x] `python manage.py test`: all tests pass
- [X] `/crafts/map-data/` in the browser shows the JSON; a region-only craft has rounded coordinates
- [X] Home page: a pin per craft, clusters that split when zooming in, popups with photo, name, country · category and a working "View craft" link
- [x] A craft named `<b>Test</b>`: the popup shows the tags as text
- [x] Error message (map-data request blocked in the browser's Network tab); empty map message is covered by the empty-list test and the code path
- [x] Keyboard: Tab reaches the markers, Enter opens the popup
- [x] Phone width, console without errors, axe without serious issues

## Entry 8: search, filters and list view (#23)

- **Issue / branch:** #23 / `23-search-filters`
- **How the AI was used:** throughout the issue, in small steps: first how search and filters should work across the list and the map, then snippets while building (the filter form, applying the filters, pagination that keeps the filters, passing the filters to the map, Bootstrap classes on widgets).
- **AI output:** [ai-log/08-search-filters-explanation.md](ai-log/08-search-filters-explanation.md)

### Key points from the explanations

- Search and filters use `GET`, so they live in the URL: shareable, the back button works, and the server keeps no state. `POST` is only for changing data.
- **One place** does the filtering, called by both the list and the map JSON (FR-05). Visibility first (`visible_to()`), then the filters, so a filter can never bring back a hidden craft.
- A Django form fits even without saving anything: it turns URL text into real values and renders the inputs. For filters, **invalid values are ignored** (old bookmarks keep working): after `is_valid()`, `cleaned_data` only contains the valid fields. An unbound form has no `cleaned_data`.
- Search is `name__icontains`. "Other" also includes crafts whose category is still pending; pending categories are never offered. Material uses `with_material()`. One colour can't match a craft twice, so no `distinct()`.
- Dropdowns offer only useful values (countries, materials and colours that visible crafts actually have). They're set in the form's `__init__`, since a `choices=` list in the class is computed once when the server starts.
- `paginator.get_page()` instead of `page()`: too high gives the last page, nonsense gives the first. Page links keep the filters: `request.GET.copy()` without `page`, then `urlencode()`.
- The map passes `window.location.search` to the JSON view, so it shows the same crafts as the list.
- Accessibility: labels on every filter, the result count with `role="status"`, pagination as `nav aria-label="Pages"` with `aria-current`.

### What was implemented

| File | What |
| --- | --- |
| `craft1/filters.py` | New. `CraftFilterForm` (search, country, category, material, colour; all optional; Bootstrap classes on the widgets; choices built from the visible crafts; approved categories only) and `filter_crafts()` (ignores invalid values, "Other" includes pending categories, material through `with_material()`). |
| `craft1/views.py` | `filtered_crafts()` (visible crafts + the form) used by the home page, the new `craft_list` (12 per page with `get_page()`, prefetched photos and categories) and `craft_map_data`; a helper for the query string without `page`. |
| `craft1/urls.py` | `crafts/` as `craft_list`. |
| `craft1/templates/craft1/_filters.html`, `_view_switch.html` | New partials: the filter row with labels, Apply and Clear; the Map / List switch keeping the filters. |
| `craft1/templates/craft1/craft_list.html` | New: heading, switch, filters, result count (`role="status"`), cards (photo, name linking to the craft page, country · category, a "Hidden by admin" badge for the owner), pagination keeping the filters, "No crafts found" with "Clear the filters". |
| `craft1/templates/craft1/home.html` | Filter row and switch above the map; the map fetches the JSON with the current filters; "No crafts match these filters" when filtering gives nothing. |
| `templates/base.html` | The header search goes to the list. |
| `craft1/static/craft1/style.css` | Map toolbar, card image and title. |
| `craft1/tests.py` | 18 tests (81 in craft1): each filter and combinations, checked in the list **and** the map JSON; search in any case; "Other" with pending categories; pending not offered; a material only in parts, listed once; only useful choices; hidden crafts; invalid values ignored; empty state; accessibility markup; the header search's target; 12 per page with the filters kept in the links; too-high page; query count fixed. |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] Header search "kilim" (or one of your craft names) opens the list with the result
- [x] List: filters alone and combined, Clear, page 2 keeps the filters, "No crafts found" for nonsense
- [x] Map: the same filters show the same crafts as the list; Map / List switch keeps the filters
- [x] A URL like `/crafts/?category=abc&country=XX` shows all crafts without an error
- [x] Phone width, keyboard (filters, cards, pagination), console without errors, axe without serious issues

## Entry 9: accounts (#24)

- **Issue / branch:** #24 / `24-accounts`
- **How the AI was used:** throughout the issue, in small steps: first what Django's auth already gives and what the use cases add (email check, `next`, POST logout, deleting an account), then snippets while building (the register form and view, the login and logout views, the logout form, the password check before deleting, the error summary, the header link with `next`, turning the password rules off for now).
- **AI output:** [ai-log/09-accounts-explanation.md](ai-log/09-accounts-explanation.md)

### Key points from the explanations

- Use Django's own auth (User, `UserCreationForm`, `LoginView`, `LogoutView`, `login_required`) instead of writing login code. No custom user model: nothing extra is needed, and the architecture doc already decided it.
- Passwords are stored as `algorithm$iterations$salt$hash` by `set_password()`, which the form's `save()` calls (NFR-02). `AUTH_PASSWORD_VALIDATORS` rejects weak passwords and the form shows their messages.
- `User.email` is optional and not unique, so the register form makes it required and checks it with `email__iexact`. The username is already checked in any case by `UserCreationForm`. Passwords are never put back into the page after an error (UC-04 3a).
- `LoginView` goes back to `next`, but only to addresses on the same site, so the login page can't be used for open redirects. The header adds `next` except on the login and register pages.
- One message for a wrong username or password, so nobody can find out which usernames exist.
- Logout is POST only (Django 5+): a GET link could be triggered by any other site. So it's a small form with a CSRF token.
- Deleting an account asks for the password again and only happens on POST. The data model's `on_delete` rules do the rest: crafts stay with "deleted user", stories and reports go.
- An error summary with `role="alert"`, links to the fields and focus moved to it, so screen reader users know the form failed. Rendering fields one by one avoids printing the login error twice.
- The password strength rules are **turned off for now** (`AUTH_PASSWORD_VALIDATORS = []`) so I can use short test passwords while developing. Hashing, matching and required passwords are unaffected. The weak-password test gets the rules back with `@override_settings`. They must be back on before deployment (#32).
- `sensitive_post_parameters` keeps passwords out of error reports. Login attempt limits, password reset and email verification are left out (no mail server); they go into the final SRS as future work.

### What was implemented

| File | What |
| --- | --- |
| `accounts/` | New app: `apps.py`, `urls.py` (`register/`, `login/`, `logout/`, `delete/`). |
| `accounts/forms.py` | `RegisterForm` (required email, unique in any case, `autocomplete="email"`); `DeleteAccountForm` (checks the user's password, `strip=False`). |
| `accounts/views.py` | `register` (sends logged-in users home, logs in after saving, message), `AccountLoginView` (own template, `redirect_authenticated_user`, welcome message), `AccountLogoutView` (POST only, message), `delete_account` (login required, password check, logs out, deletes, message); `sensitive_post_parameters` on my own views. |
| `accounts/templates/accounts/` | `register.html`, `login.html` (with the hidden `next`), `delete_account.html` (what is kept and what is deleted, Cancel). Fields rendered one by one with crispy. |
| `templates/_form_errors.html` | New include: error summary with `role="alert"`, links to the fields, focus moved to it. |
| `templates/base.html` | Header: "Log in" (with `next`, `aria-current` on its own page) and "Register" for visitors; "Admin" for staff; a menu with the username, "Delete account" and the "Log out" form for users. The placeholder comment is gone. |
| `config/settings.py` | `accounts` in `INSTALLED_APPS`; `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`; `AUTH_PASSWORD_VALIDATORS` emptied for now (back before #32). |
| `config/urls.py` | `accounts/` included. |
| `craft1/static/craft1/style.css` | Width of the account pages. |
| `accounts/tests.py` | 29 tests: register (fields, login after, hashed password, missing email, username and email used in any case, values kept except passwords, weak password (with the rules switched back on for that test) and different passwords, error summary, logged-in user sent home), login and logout (`next`, no `next`, `next` to another site, same message for wrong password and unknown user, logged-in user sent home, GET logout refused, POST logout), header (visitor, user, staff, no `next` on the login page), delete account (needs login, wrong password, deletes and logs out, crafts stay without an author, stories and reports gone, "deleted user" on the craft page, GET deletes nothing). |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] Register a new user: logged in straight away, on the home page, with the welcome message
- [x] Register errors: the same username or email again (other case), two different passwords; the form keeps username and email, the error box at the top gets focus
- [x] A short password like `test` is accepted for now (rules off), and is still stored hashed
- [x] The password is hashed in the admin (Users → the new user → "Password: algorithm: pbkdf2_sha256 …")
- [x] Log in from a craft page comes back to it; a wrong password shows one message; `?next=https://example.com/` goes home
- [x] Header for visitor, user and staff; Log out works from the menu
- [x] Delete a test account: wrong password refused; right password deletes it, its craft shows "deleted user", its story is gone
- [x] Phone width, keyboard (menu, forms), console without errors, axe without serious issues

## Entry 10: add, edit and delete a craft, basic (#25)

- **Issue / branch:** #25 / `25-craft-form`
- **How the AI was used:** throughout the issue, in small steps: first how one form serves add and edit, the location picker, photos as a formset, checking and resizing photos, owner-only access and deleting; then snippets while building (the craft form, resizing, the photo form and formset, the shared add / edit view, the location picker script, a test image).
- **AI output:** [ai-log/10-craft-form-explanation.md](ai-log/10-craft-form-explanation.md)

### Key points from the explanations

- One `ModelForm` for add and edit (`instance=craft`). Fields the user must not set (author, hidden, timestamps) are left out of `fields`, so a posted value can't change them. The view sets the author on add only.
- Categories: approved ones plus the craft's own on edit. Year made not in the future; a region name when "region only" is chosen. The server check is the real one, not the browser's `required`.
- Location: hidden latitude / longitude filled by a Leaflet map (click, draggable marker, `latlng.wrap()` for longitudes past ±180). The hidden fields are optional on the form and checked in `clean()`, with one error shown under the map. Without a mouse: arrow keys and +/- on the map, a "Use the map centre" button and a `role="status"` message.
- Photos as an inline formset, one row per photo with its own alt text: empty rows skipped, delete checkboxes on existing photos, max 10, "at least one" in the formset's `clean()` (covers add and removing the last photo on edit). Existing photos have no file field, so no old files are left behind.
- Both the form and the formset are validated before checking either, then saved in `transaction.atomic()`: craft, `save_m2m()`, formset with `instance = craft`. The form needs `multipart/form-data` and `request.FILES`. Browsers can't keep chosen files after an error.
- Photo checks: size from `upload.size`, type from the format **Pillow** found (not the name or content type). Resized in `clean_image()`: `exif_transpose()`, white background for transparent PNGs, `thumbnail((1600, 1600))` (never enlarges), JPEG quality 85, returned as a `ContentFile` so the normal storage saves it (works with #30 too).
- `get_own_craft_or_403()` starts from `visible_to()` (someone else's hidden craft is a 404), raises `PermissionDenied` for anyone but the author; crafts of deleted users only in the admin. `@login_required` sends visitors to log in and back. Hiding the buttons is only cosmetic.
- Delete: confirmation page on GET, deletes on POST only; photos cascade and the existing signal deletes their files.
- Tests use a temporary `MEDIA_ROOT`, Pillow-made images in `SimpleUploadedFile`, `mock.patch` for the 5 MB limit, and the formset's management fields.
- **Found while checking:** submitting the form with empty required fields showed none of my error messages. The browser's own check (`required` attributes) stopped the submit before the server saw it, and only showed a short bubble. `novalidate` on the forms lets the server's validation and the error summary handle every error; the `required` attributes stay for screen readers. Also added to the register, login and delete account forms from #24.

### What was implemented

| File | What |
| --- | --- |
| `craft1/forms.py` | New. `CraftForm` (basic fields, labels and help texts, hidden latitude / longitude, radio buttons for the precision, material checkboxes, approved categories plus the current one, future year refused, location and region name checked in `clean()`); `resize_photo()`; `PhotoForm` (image, required alt text, caption; no file field for existing photos; 5 MB and JPG / PNG checks; resize); `BasePhotoFormSet` (at least one photo) and `PhotoFormSet` (3 empty rows, max 10, delete on existing). |
| `craft1/views.py` | `get_own_craft_or_403()`; `craft_form_page()` shared by `craft_add` and `craft_edit` (both forms validated, saved in a transaction, author on add, messages, redirect to the craft page); `craft_delete` (confirmation, POST only, message). All `login_required` and GET / POST only. |
| `craft1/urls.py` | `crafts/add/`, `crafts/<id>/edit/`, `crafts/<id>/delete/`. |
| `craft1/templates/craft1/craft_form.html` | New. `novalidate`, so the server shows every error. Two columns as in wireframe 3: text fields on the left; map with help text, "Use the map centre", status message and location error, precision and region name, photo rows (fieldsets, preview of existing photos) on the right. Leaflet script for the picker. |
| `craft1/templates/craft1/craft_confirm_delete.html` | New. What is deleted, Delete and Cancel. |
| `accounts/templates/accounts/register.html`, `login.html`, `delete_account.html` | `novalidate` on the forms, like the craft form. |
| `templates/_form_errors.html` | Also lists formset errors ("Photo 2, Alt text") and hidden-field errors (no link, "Location"). |
| `templates/base.html` | "Add craft" is a real link. |
| `craft1/templates/craft1/craft_detail.html` | Edit and Delete are links for the owner; placeholder comment removed. |
| `craft1/static/craft1/style.css` | Picker map height and crosshair cursor, material checkboxes side by side, photo previews. |
| `craft1/test_craft_form.py` | New, 33 tests: add (login redirect, form page, header link, saved with author and materials, resize to 1600 and JPEG, small photo not enlarged, required fields keep the text, no location, out of range, no photo, no alt text, gif, not an image, too big, region needs a name and hides the exact location, future year, pending category); edit (filled in, 403 for another user / staff / a deleted author's craft, login redirect, saved with the author unchanged, alt text changed, last photo stays, removed photo's file deleted, photo added, owner's links); delete (GET asks, POST deletes with the files, 403 for others, 404 for someone else's hidden craft). |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] Add a craft with two photos (one big phone photo): saved, the craft page opens, I'm the contributor, the big photo is at most 1600 px
- [x] Errors: empty required fields, no location, no photo, missing alt text, a .gif; the text stays, the error box gets focus
- [x] Region only with a region name: the craft page and the map show the circle / rounded location
- [x] Edit: values filled in, a change is saved, a photo added and one removed, the last photo can't be removed
- [x] Another user gets 403 on the edit and delete URLs; a visitor is sent to log in
- [x] Delete: confirmation, then the craft and its photo files are gone
- [x] Location without a mouse (arrow keys + "Use the map centre"); phone width; console without errors; axe without serious issues

## Entry 11: add and edit a craft, extras (#26)

- **Issue / branch:** #26 / `26-craft-form-extras`
- **How the AI was used:** throughout the issue, in small steps: first how the extras fit into the #25 form (colours, typed materials, parts, details as JSON, sources, suggesting a category, "add another" rows, errors); then snippets while building (swatches, material names, the category decision, the details formset, the constraint message, the "add another" script, management fields in tests).
- **AI output:** [ai-log/11-craft-form-extras-explanation.md](ai-log/11-craft-form-extras-explanation.md)

### Key points from the explanations

- Everything goes into the #25 form and view: three new fields on the craft form, three more formsets next to the photos, all validated together and saved in one transaction. All optional.
- Colours: the M2M field rendered one checkbox at a time, the swatch from `choice.data.value.instance.hex`, `aria-hidden`, and the name as the label so colour never carries the meaning alone.
- Typed materials: split on commas, trimmed, de-duplicated with `casefold()`, matched with `name__iexact` so "wool" uses the existing "Wool"; added in `_save_m2m()`. "At least one material" means ticked or typed.
- Parts: inline formset, materials as the same comma-separated text, set in the part form's `_save_m2m()`; duplicate part names checked in the formset's `clean()` (the formset doesn't check expression constraints between rows); materials prefetched for the edit form.
- Details: a plain `formset_factory` (the data is a JSON dict, not a table), both name and value or neither, no duplicate names, limits from the model's constants; turned into the dict before `craft.save()`.
- Sources: inline formset; the check constraint gets a `violation_error_message`, so the form shows "Add a link, a description, or both." once instead of the constraint's generic text plus the model's `clean()`. Needs a migration (message only).
- Suggested category: decided in `clean()` (both / neither refused; approved name used, pending reused, rejected refused), created in `save()` with `suggested_by`, so nothing is created when the page fails. Filters and choices from #23 and #25 already handle pending categories.
- "Add another": the formset's `empty_form` in a `<template>`, `__prefix__` replaced with `TOTAL_FORMS`, the count increased, the button hidden at the maximum, focus moved to the new row. Without the script there's always an empty row, and the button starts hidden.
- The error summary loops over `(label, formset)` pairs and lists field errors, row errors and list errors.

### What was implemented

| File | What |
| --- | --- |
| `craft1/forms.py` | `parse_material_names()`, `get_or_create_materials()`. `CraftForm`: `colors`, `new_materials`, `new_category` (with `user`), materials and category checked together in `clean()`, the category decision, category created in `save()`, typed materials added in `_save_m2m()`. New `PartForm` / `BasePartFormSet` / `PartFormSet`, `SourceForm` / `SourceFormSet`, `AttributeForm` / `BaseAttributeFormSet` / `AttributeFormSet`, `attribute_rows()`. |
| `craft1/models.py` | `violation_error_message` on the source constraint; `Source.clean()` removed. |
| `craft1/migrations/0007_...` | Made with `makemigrations`: the constraint's new message. |
| `craft1/views.py` | `craft_form_page()` builds and validates the four formsets, sets `attributes` from the details, saves the formsets after the craft, passes `formsets` and `formset_errors` to the template. |
| `craft1/templates/craft1/craft_form.html` | Other materials, colour checkboxes with swatches, suggested category; parts, details and sources below in three columns; "add another" script. |
| `craft1/templates/craft1/_formset.html`, `_formset_row.html` | New: a list of rows with heading, help, list errors, the empty row in a `<template>` and the hidden "add another" button; one row as a fieldset with its errors. |
| `templates/_form_errors.html` | Loops over all formsets: list, row and field errors. |
| `craft1/static/craft1/style.css` | Small swatches. |
| `craft1/test_craft_form.py` | `management()` helper; the #25 posts include the new formsets' management fields. |
| `craft1/test_craft_form_extras.py` | New, 34 tests: colours (3), materials (4), parts (5), details (6), sources (5), category suggestions (10), "add another" markup (1). |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] A craft with colours, a typed material that exists in another case and a new one, two parts, two details and two sources: all on the craft page, no duplicate materials in the admin
- [x] Edit: all of it filled in; a part, a detail and a source removed
- [x] Errors: duplicate part names, a detail without a value, an emptied source; listed in the error box with links
- [X] Suggested category: pending in the admin with me as suggester, the craft under "Other", not offered to another user; a rejected name refused
- [X] "Add another" adds rows and moves the focus; the form still works with JavaScript turned off
- [X] Keyboard (colour checkboxes, buttons), phone width, console without errors, axe without serious issues

## Entry 12: stories (#27)

- **Issue / branch:** #27 / `27-stories`
- **How the AI was used:** throughout the issue, in small steps: first how one page per craft fits "one story per user", why loading only your own story replaces an ownership check, hidden crafts and stories, line breaks and the length limit, showing stories safely, the craft page links and an accessible counter; then snippets while building (the views, the line-break field, finding your own story in the prefetched list, the counter).
- **AI output:** [ai-log/12-stories-explanation.md](ai-log/12-stories-explanation.md)

### Key points from the explanations

- One page per craft (`crafts/<id>/story/`) for writing and editing: the view loads the user's story for that craft or starts a new one, so a second story is impossible and the unique constraint never fires. Delete at `crafts/<id>/story/delete/`.
- The views only ever load `filter(craft=craft, author=request.user)`, so there is no URL for someone else's story at all, which is safer than loading by id and remembering to check the author.
- `craft`, `author`, `is_hidden` and `hidden_reason` aren't form fields: the view sets the first two, and a hidden story stays hidden when its author edits it.
- The craft comes from `visible_to()`: someone else's hidden craft gives 404. `@login_required` sends visitors to log in and back.
- Browsers send textarea line breaks as `\r\n` but count them as one character, so `\r\n` becomes `\n` in the field's `to_python()`, before the 3000 limit is checked. Browser, counter and server then agree.
- `linebreaksbr` escapes before adding `<br>`, so HTML in a story shows as text; never `|safe` on user text.
- Craft page: "Write a story" / "Edit your story" / "Log in to write a story"; Edit and Delete on the user's own story with visually hidden "your story"; anchors so saving scrolls to the story. The user's own story is found in the prefetched list, so no extra query.
- Counter: a visible one updated on every key press but hidden from screen readers, and a polite live region updated only after a pause, so screen readers aren't interrupted at every key. Works without JavaScript thanks to the help text and `maxlength`.

### What was implemented

| File | What |
| --- | --- |
| `craft1/forms.py` | `LongTextField` (`\r\n` → `\n`) and `StoryForm` (text only, label, help text with the limit). |
| `craft1/views.py` | `story_edit` (write or edit your own story on a visible craft, messages, redirect to the story's anchor) and `story_delete` (confirmation, POST only); both `login_required` and GET / POST only. `craft_detail` passes `own_story`, found in the prefetched stories. |
| `craft1/urls.py` | `crafts/<id>/story/` and `crafts/<id>/story/delete/`. |
| `craft1/templates/craft1/story_form.html` | New: title for write or edit, link back to the craft, notice for a hidden story, error summary, the text field, visible counter and polite live region with the script. |
| `craft1/templates/craft1/story_confirm_delete.html` | New: the start of the story, Delete and Cancel. |
| `craft1/templates/craft1/craft_detail.html` | "Write a story" / "Edit your story" / "Log in to write a story"; `id` on the section and each story; Edit and Delete on your own story. Placeholder comment removed. |
| `craft1/static/craft1/style.css` | Width of the story page. |
| `craft1/test_stories.py` | New, 21 tests: writing (login redirect, empty form markup, saved and shown, second visit edits the same story, empty or only spaces, too long, exactly the limit, line breaks counted once, HTML escaped, other users' stories untouched, someone else's hidden craft, hidden story stays hidden, error summary); deleting (GET asks, POST deletes with reports, 404 without a story, login redirect); craft page links (visitor, user without a story, author, another user's story). |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] Write a story on someone else's craft: shown with my name and the date, the page scrolls to it
- [x] "Edit your story" opens it filled in; a change is saved; still one story in the admin
- [x] Empty text and only spaces refused; the counter counts down and stops at 3000
- [x] `<b>test</b>` and a line break show as text and a new line
- [x] Hidden by an admin: the edit page says so, and after saving it's still hidden
- [x] Delete: confirmation, then gone; a visitor gets "Log in to write a story"
- [x] Keyboard, screen reader announces the counter after a pause (or the live region checked in the browser's accessibility tree), phone width, console without errors, axe without serious issues

## Entry 13: reporting and moderation (#28)

- **Issue / branch:** #28 / `28-reports-moderation`
- **How the AI was used:** throughout the issue, in small steps: first the two halves (reporting on the site, deciding in the admin), what the form may and may not set, who can report what, reporting twice, the craft page links, how to show reports in the admin, and admin actions with an intermediate page; then snippets while building (the report view, closing all open reports, counting open reports on the same item, the hide action and its page, open reports first).
- **AI output:** [ai-log/13-reports-moderation-explanation.md](ai-log/13-reports-moderation-explanation.md)

### Key points from the explanations

- The form only has reason and comment; the view sets the reporter and the target, so nobody can report in someone else's name or about another item. The target goes on the instance before `is_valid()`, because `Report.clean()` checks it.
- Reasons as radio buttons without a blank choice; a 1000-character limit on the comment (the model has none), counting line breaks once like stories.
- Login required; only visible items (a story also needs a visible craft), 404 otherwise; your own craft or story 403. The craft owner can report someone else's story on it.
- A second open report is caught before the database: "You already reported this ..." on GET and POST, with the `IntegrityError` caught for double submits. Reporting again is fine after the report was closed.
- Admin list: open reports first and grouped by item (annotation + `get_ordering()`, since `ordering` can't use annotations), the number of open reports on the same item (a `Subquery`, with `order_by()` cleared so the default ordering doesn't split the count), links to the item in the admin and on the site.
- Reports are read-only, can't be added in the admin, and have no bulk delete; but delete permission stays, or the admin would refuse to delete crafts and users that have reports.
- Actions on the items behind the selected reports (no duplicates): hide (intermediate page for the reason the owner sees), delete (confirmation page), dismiss; each closes every open report on the item with `resolved_at`, in one transaction. An intermediate page returns a `TemplateResponse` that posts back `action`, `_selected_action` and `apply`.
- The logic lives in `moderation/services.py`, so the craft and story admin reuse it for their own hide / unhide actions, and the reports show as a read-only inline there.
- **Found by the tests:** every admin page for reports failed with `FieldError: Cannot resolve keyword 'open_first'`. The suggested ordering by an annotation's name doesn't work: `ModelAdmin.get_queryset()` applies `get_ordering()` before the subclass adds the annotation. `get_ordering()` now returns the `Case(...)` expression itself (explanation section 14). One test also checked a message after `assertRedirects()` had already loaded the page and used it up; it now passes `fetch_redirect_response=False` (section 15).

### What was implemented

| File | What |
| --- | --- |
| `moderation/forms.py` | New. `ReportForm` (reason radios, optional comment up to 1000), `HideForm` (the reason for the owner). |
| `moderation/views.py` | `report_page()` shared by `report_craft` and `report_story`: own content 403, already-open check, target on the instance, `IntegrityError` caught, message and redirect. Login required, GET / POST only, only visible items. |
| `moderation/urls.py` | New: `crafts/<id>/report/`, `stories/<id>/report/`; included in `config/urls.py`. |
| `moderation/services.py` | New: `reports_on()`, `close_open_reports()`, `hide()`, `unhide()`, `dismiss()`, `delete()`, `label()`, `targets_of()`. |
| `moderation/admin_actions.py` | New: the confirmation page and the hide / unhide helpers, used by all three admins. |
| `moderation/admin.py` | `ReportAdmin`: item link, open count, short comment, open first (an expression in `get_ordering()`) and grouped by item, all fields read-only, no add, no bulk delete, link to the item on the site; actions hide / delete / dismiss. |
| `moderation/templates/moderation/report_form.html` | New: what is reported (the craft's name, or the story's start), "already reported" notice, reason and comment, error summary. |
| `moderation/templates/admin/moderation/confirm_action.html` | New: the intermediate page for hide and delete. |
| `craft1/admin.py` | Read-only report inlines on crafts and stories; hide / unhide actions on both. |
| `craft1/templates/craft1/craft_detail.html` | "Report" is a real link for non-owners; "Report" links on other people's stories. |
| `moderation/test_report_views.py` | New, 22 tests for reporting on the site and the craft page links. |
| `moderation/test_admin.py` | New, 18 tests for the admin list, the actions and the craft / story admin. |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] Report someone else's craft and story: "Thanks, an admin will check this"; a second time shows "You already reported this ..."
- [x] My own craft and story have no Report link; the report URL of my own craft gives 403
- [x] Admin: two reports on one craft from two users show "2" open reports; open ones are at the top
- [x] Hide from one report: the reason page, then the craft is hidden, both reports resolved; as a visitor the craft is gone, as the owner I see the reason
- [x] Dismiss and delete work; delete asks first
- [x] Reports can't be edited or added in the admin; hide / unhide from the craft and story admin
- [x] Keyboard on the report form, phone width, console without errors, axe without serious issues

## Entry 14: category review (#29)

- **Issue / branch:** #29 / `29-category-review`
- **How the AI was used:** throughout the issue, in small steps: first where the decision happens (the admin's Category page), what the list needs to show, approve, merge and reject as "move the crafts, then delete or mark", what the actions may touch, and deleting; then snippets while building (the operations, the craft count with a link, the target form, reusing the intermediate page).
- **AI output:** [ai-log/14-category-review-explanation.md](ai-log/14-category-review-explanation.md)

### Key points from the explanations

- Everything happens in the Django admin's Category page: three actions, with the intermediate page from #28 reused.
- The list shows the suggester and a craft count (`Count("crafts")`) that links to the crafts; pending first through a `Case` expression in `get_ordering()`. Renaming is normal editing, refused for existing names by the existing constraint.
- Approve only changes the status: the crafts already point at the category and stop counting as "Other".
- Merge and reject both move the crafts to a chosen approved category, then delete (merge) or mark rejected (reject), in one transaction. Rejected ones are kept so #26 can refuse the same name again. The move must come first because `Craft.category` is `PROTECT`.
- The actions only touch pending suggestions and never "Other"; skipped rows are reported. The target is always approved and never one of the selected suggestions.
- The operations work on a list of ids, because the admin's queryset is annotated and grouped; they live in `craft1/categories.py`.
- Deleting a category with crafts is already refused by the admin's protected-objects page; a test keeps it that way.

### What was implemented

| File | What |
| --- | --- |
| `craft1/categories.py` | New: `reviewable()`, `reviewable_ids()`, `approve()`, `merge()`, `reject()` (crafts moved and the suggestion deleted or marked, in a transaction; only approved targets). |
| `craft1/forms.py` | `MoveCraftsForm` (approved categories only). |
| `craft1/admin.py` | `CategoryAdmin`: craft count with a link to the crafts, pending first, actions approve / merge / reject with the target page, skipped rows reported. |
| `moderation/admin_actions.py` | The intermediate page can be given its own labels. |
| `craft1/test_category_review.py` | New, 15 tests: list (non-staff, pending first with suggester and count, rename refused, delete refused), approve (approved and usable, skips approved and "Other"), merge (asks where to, moves and deletes, pending target refused, approved skipped, nothing to do), reject (moves and keeps rejected, name can't be suggested again, target required, "Other" never rejected). |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] A suggestion with two crafts: pending at the top, with its suggester and "2" linking to the two crafts
- [x] Rename it, then approve it: it appears in the craft form and the filters, its crafts no longer under "Other"
- [x] Merge a second suggestion into an existing category: its crafts moved, the suggestion gone
- [x] Reject a third: its crafts moved, the suggestion rejected; suggesting the same name again is refused
- [x] Selecting an approved category or "Other" with merge / reject leaves it alone, with a message
- [x] Deleting a category that still has crafts is refused

## Entry 15: photo storage in the database (#30)

- **Issue / branch:** #30 / `30-database-storage`
- **How the AI was used:** throughout the issue, in small steps: first why a storage class is enough (and why the Photos rules make it work), the table, the storage methods, serving the files safely, the one setting, and what not to put in the admin; then snippets while building (the storage, the view, settings and URLs, running the tests on the database storage).
- **AI output:** [ai-log/15-database-storage-explanation.md](ai-log/15-database-storage-explanation.md)

### Key points from the explanations

- Fields hand files to a storage object for saving, URLs and deleting, so a different storage in settings moves every photo without changing models, forms or views. That relies on the Photos rules (only `.url`, `.open()`, `.delete()`; no `MEDIA_ROOT` or `os.remove()`); checked with a search first.
- `StoredFile` (unique name, `BinaryField` content, size, date) in its own app `filestore`, because it belongs to the storage, not to crafts.
- `DatabaseStorage` implements `_save`, `_open`, `exists`, `delete`, `size`, `url`. `Storage.save()` already makes names unique through `exists()`. `bytes()` around the PostgreSQL `memoryview`; `@deconstructible`; the model imported inside the methods so settings can load the class early.
- The view serves only jpg / png with the content type from a fixed list (an uploaded `.html` served from our domain could run scripts), a one-year `immutable` cache (names never change), `nosniff`, GET / HEAD only, 404 for anything else.
- `MEDIA_STORAGE` from the environment: `filesystem` by default, `database` for deployment, anything else stops the site with `ImproperlyConfigured` so a typo can't silently fall back to the disk. `STORAGES` needs `staticfiles` too. The URLs follow the setting, never both.
- `StoredFile` isn't in the admin; its rows are managed through the photos.

### What was implemented

| File | What |
| --- | --- |
| `filestore/` | New app: `apps.py`, `models.py` (`StoredFile`), `migrations/0001_initial.py` (made with `makemigrations`). |
| `filestore/backends.py` | `media_backend()`: setting value → storage class, `ImproperlyConfigured` for unknown values. |
| `filestore/storage.py` | `DatabaseStorage`. |
| `filestore/views.py` | `serve_stored_file`: images only, cache and `nosniff` headers, `Content-Length`, GET / HEAD only. |
| `config/settings.py` | `filestore` in `INSTALLED_APPS`; `MEDIA_STORAGE` and `STORAGES`. |
| `config/urls.py` | The database view or the development media route, depending on `MEDIA_STORAGE`. |
| `.env.example` | `MEDIA_STORAGE=filesystem` with a note. |
| `filestore/test_urls.py`, `filestore/tests.py` | New, 17 tests: the setting (2), the storage (5), the view (5), photos through the site with the database storage (5). |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] The whole suite also passes with `MEDIA_STORAGE=database`
- [x] With the default setting: adding a craft with a photo works as before, the file is in `media/`
- [x] With `MEDIA_STORAGE=database`: a new craft's photo shows on the craft page, the list and the map; nothing new in `media/`; the row is in the `filestore_storedfile` table
- [x] The photo URL's response headers show the cache line and `nosniff` (Network tab); a wrong name gives 404
- [x] Deleting that craft removes its stored file
- [x] `MEDIA_STORAGE=s3` stops `runserver` with the "MEDIA_STORAGE must be one of" message

## Entry 16: sample data (#31)

- **Issue / branch:** #31 / `31-sample-data`
- **How the AI was used:** throughout the issue, in small steps: first why a command instead of a fixture, the data file, checking everything before writing, running twice, sample contributors, removing, photos and credits, and what the content should cover; then snippets while building (the command, loading in a transaction with file cleanup, a photo from disk, finding real sample users, writing files on Windows). The craft texts were drafted with the assistant and checked by me.
- **AI output:** [ai-log/16-sample-data-explanation.md](ai-log/16-sample-data-explanation.md)

### Key points from the explanations

- A management command instead of a fixture: fixtures carry primary keys, can't resize or store photos through the storage, and can't skip or remove what they added. The logic is in `craft1/sample.py`, the command is thin.
- One JSON file with names instead of ids; materials reused in any case like in the form; `suggest_category` becomes a pending category by its author.
- The whole file is checked first and **all** problems are listed together; model rules stay in `full_clean()`. Writing happens in one transaction, and photo files saved before a failure are deleted again.
- A craft is found by name and sample author and skipped if it exists, so running twice adds nothing.
- Sample contributors start with `sample-` and have no usable password; `--remove` only touches users that are in the file, have the prefix *and* no usable password, so a real `sample-…` account is safe.
- Removing deletes the crafts before the users (`author` is `SET_NULL`), then the users, then their suggested categories if unused; materials stay.
- Photos only own or freely licensed; resized with the form's `resize_photo()` and saved through the storage; the credit is the caption (CC needs it visible) and `--write-credits` builds `CREDITS.md` from the same data. `--without-photos` for trying it first.
- Tests use a small temporary file and generated photos, plus one test that the real `crafts.json` is valid.
- **Found by the tests:** every load failed with "Ensure that there are no more than 6 decimal places". JSON numbers arrive as Python floats, and `37.87` as a float is really `37.8699999999999…`, which is what `full_clean()` checks against the `DecimalField`. The coordinates now go through `Decimal(str(value))`, rounded to 6 decimals (explanation section 15).

### What was implemented

| File | What |
| --- | --- |
| `craft1/sample.py` | New: `read()`, `validate()` (every problem listed), `load()` (transaction, file cleanup), `coordinate()` (float → `Decimal` via `str`), `add_craft()`, `remove()`, `write_credits()`, `summary()`. |
| `craft1/management/commands/load_sample_data.py` | New: the command with `--file`, `--remove`, `--without-photos`, `--write-credits`. |
| `craft1/sample_data/crafts.json` | New: 5 sample contributors and 13 crafts from 12 countries on six continents, with region-only locations, makers, parts, details, colours (including multicolour), sources, 3 stories, an open report and a "Stone carving" suggestion; 15 photo entries with alt text written for the photos actually used and credits filled in by me. Dropped: the Hmong story cloth and the Harari basket (no suitable freely licensed photo) and the Maasai collar (its only photo came from Instagram with a license that couldn't be checked). Locations moved to where the photographed pieces come from (kilim: Van; kente: Volta Region; suzani: Tajikistan; zellige: Marrakesh; batik: Lasem); the Inuit carving got its carver and year from the photo's description. |
| `craft1/sample_data/photos/` | The 15 photos, resized, own or freely licensed. |
| `CREDITS.md` | Written with `--write-credits`. |
| `README.md` | "Sample data" section. |
| `Documents/StyleGuide.md` | The phone-width check removed (NFR-01 dropped, recorded for the final SRS). |
| `craft1/test_sample_data.py` | New, 19 tests: loading (6), broken data (6), removing (4), credits and the real file (3). |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] `load_sample_data --without-photos` on my database: 13 crafts, pins on six continents
- [x] All 15 photos in place with credits; `load_sample_data` (after `--remove`) adds them; captions show the credits
- [x] Running it again: "Nothing to add"
- [x] Every feature visible somewhere: region circle, maker, parts, details, colours with multicolour, several photos, sources, stories, the open report in the admin, "Stone carving" pending
- [x] `--remove`: the sample crafts and users are gone, my own crafts are still there
- [x] `--write-credits` wrote `CREDITS.md` with all 15 photos
- [x] I read through every craft text and checked the sources open

## Entry 17: error pages and error handling (#35)

- **Issue / branch:** #35 / `35-error-pages`
- **How the AI was used:** throughout the issue, in small steps: first what Django already does for errors, what each page should say, which pages can use `base.html`, CSRF failures, logging, and how to test errors; then snippets while building (the CSRF view, the logging setting, test-only URLs, testing the 500 page).
- **AI output:** [ai-log/17-error-pages-explanation.md](ai-log/17-error-pages-explanation.md)

### Key points from the explanations

- With `DEBUG=False` Django turns `Http404`, `PermissionDenied`, `SuspiciousOperation` and other exceptions into 404 / 403 / 400 / 500 and renders `404.html`, `403.html`, `400.html`, `500.html` if they exist; no custom handlers needed. With `DEBUG=True` the debug pages stay.
- Each page says what happened in plain words and where to go next, with a title and a heading; the number is decoration. Hidden crafts are 404, so the 404 text doesn't mention hiding from the visitor.
- 404 and 403 are rendered with the request, so they use `base.html`; 400 is rendered without it but `base.html` still works. The 500 page is a standalone HTML file with inline CSS and no template tags, so it can't fail for the same reason as the error it reports.
- CSRF failures get their own friendly page through `CSRF_FAILURE_VIEW`; the technical reason only with `DEBUG` on.
- Without `ADMINS`, Django's default logging loses 500s when `DEBUG` is off; `LOGGING` now sends `django.request` errors with their traceback to the console, which the host collects. Level `ERROR`, so 404s don't fill the log.
- Errors are tested with a test-only URL module (views that fail on purpose), `raise_request_exception=False`, `assertLogs`, `enforce_csrf_checks=True`, and `status_code=` in `assertContains`.

### What was implemented

| File | What |
| --- | --- |
| `templates/404.html`, `403.html`, `400.html`, `403_csrf.html` | New: error pages in the site's layout with a heading, a short explanation and links to the map and the craft list. |
| `templates/_error_links.html` | New: the two links, shared. |
| `templates/500.html` | New: standalone page, inline CSS in the site's colours, a plain link home. |
| `config/views.py` | New: `csrf_failure()` rendering `403_csrf.html` with status 403, the reason only with `DEBUG`. |
| `config/settings.py` | `CSRF_FAILURE_VIEW` and `LOGGING`. |
| `craft1/static/craft1/style.css` | Width of the error pages and the big number. |
| `Documents/StatusCodes.md` | New: the status codes the site uses, when, and what visitors see, for the final SRS. |
| `config/test_urls.py`, `config/tests.py` | New, 9 tests: 404 (unknown URL, someone else's hidden craft), 403, 400, 500 (no details, logged), the CSRF page, a valid token still works, and with `DEBUG=True` the debug 404 and the CSRF reason. |

### Checked by

- [x] `python manage.py test`: all tests pass (status codes, templates, texts and links of every error page, the 500 page without details and logged, the CSRF page, the debug pages with `DEBUG=True`)

## Entry 18: deployment (#32)

- **Issue / branch:** #32 / `32-deployment`
- **How the AI was used:** throughout the issue, in small steps: first comparing free hosts with their current terms (I chose Render alone), then the Blueprint, gunicorn and WhiteNoise, settings from the environment, the HTTPS settings behind Render's proxy, turning the password rules back on, working without a shell, and what the README needs; then snippets while building (`render.yaml`, `build.sh`, the settings helpers, testing the HTTPS settings, commands against the Render database).
- **AI output:** [ai-log/18-deployment-explanation.md](ai-log/18-deployment-explanation.md)

### Key points from the explanations

- Host (TD-10): Render's free web service and free PostgreSQL. Trade-offs accepted: the database is deleted after 30 days, the app sleeps after 15 minutes (first visit about a minute), no shell, no backups. Render + Neon, Railway, Koyeb and PythonAnywhere were compared.
- A Blueprint (`render.yaml`) creates the database, the web service and its variables, so re-creating after 30 days is repeatable. gunicorn binds to `0.0.0.0:$PORT`. `SECRET_KEY` with `sync: false` (Render's generated key is 44 characters, `check --deploy` wants 50), pasted in the dashboard, never in the repo. Python pinned with `.python-version`.
- `build.sh` (run with `bash`, LF endings via `.gitattributes`): install, `collectstatic`, `migrate`, `load_sample_data` (safe to repeat, so the sample data comes back after a new database).
- WhiteNoise right after the security middleware serves static files; the manifest storage (hashed, compressed names) only with `DEBUG` off, because it needs `collectstatic`.
- Hosts and CSRF origins include `RENDER_EXTERNAL_HOSTNAME` automatically; database connections are health-checked. The logic is in small functions taking the environment as a dict, so it can be tested.
- HTTPS settings only with `HTTPS_ONLY=True` (so `DEBUG=False` on a laptop still works): trust the proxy's `X-Forwarded-Proto` (or the redirect loops), redirect to HTTPS, secure cookies, HSTS one hour to start; preload left off and explained (W021).
- Password rules back on. One-off commands (the demo staff account) run on the laptop against the database's external address.

### What was implemented

| File | What |
| --- | --- |
| `render.yaml` | New: database `crafts-db` and web service `indigenous-crafts` on the free plan, build and start commands, environment variables. |
| `build.sh`, `.gitattributes`, `.python-version` | New: the build script; LF endings for shell scripts; Python 3.13. |
| `config/deploy.py` | New: `allowed_hosts()`, `trusted_origins()`, `https_settings()`, `static_backend()`. |
| `config/settings.py` | Hosts and CSRF origins from the helpers, WhiteNoise middleware, `STATIC_ROOT`, the static storage by `DEBUG`, database health checks, password rules back on, HTTPS settings from `HTTPS_ONLY`. |
| `requirements.txt` | gunicorn 26.2.0, whitenoise 6.12.0. |
| `.env.example` | The server-only variables, commented out. |
| `README.md` | "Deployment": address and database expiry date, the one-minute wake-up, deploying with the Blueprint, the environment variables, commands against the Render database, starting over after expiry, the W021 note. |
| `config/test_deploy.py` | New, 12 tests: the settings helpers (6), middleware order and password rules (2), HTTPS redirect, HSTS behind the proxy and secure cookies (3), a weak password refused with the real settings (1). |
| Issues doc, #32 | TD-10. |

### Checked by

- [x] `python manage.py test`: all tests pass (also once with `DEBUG=False` after `collectstatic`)
- [x] `check --deploy` with the Render settings: only W021
- [x] Render: the Blueprint created the database and the web service; the build log shows `collectstatic`, `migrate` and `load_sample_data` without errors
- [x] The site loads over HTTPS, `http://` redirects; styles, map and sample photos show
- [x] After a manual redeploy, the sample photos and a newly uploaded photo are still there
- [x] Registering with a weak password is refused; a new user can add a craft with a photo and write a story
- [x] The staff demo account (made from the laptop) can open the admin and review reports and categories
- [x] Error pages on the site (moved from #35): 404, 403, "form expired", the crash in the log, axe on 404 and 403
- [x] The README has the real address and the database's expiry date; no secret in the repository

## Entry 19: merging materials and the admin's name (#37)

- **Issue / branch:** #37 / `admin-changes`
- **How the AI was used:** first why merging duplicates afterwards instead of reviewing new materials before use, what a merge has to do with crafts and parts, and how to reuse the category actions' confirmation page; then snippets while building (the merge function, the counts in the admin list, the action, the admin's name, the tests).
- **AI output:** [ai-log/19-admin-materials-explanation.md](ai-log/19-admin-materials-explanation.md)

### Key points from the explanations

- A review step before new materials are used would change the craft form, the filters, the sample loader and many tests just before the demo; merging in the admin afterwards fixes duplicates without changing anything for contributors. Renaming already worked.
- A merge adds the kept material to every craft and every part that used one of the others, then deletes the others, in one transaction. `add()` doesn't duplicate a row, so a craft that had both keeps it once. The kept material is never deleted.
- The logic is in `craft1/materials.py`, next to `categories.py`, so the admin only calls it and it is testable on its own.
- The action reuses `confirm_page`: the first step lists the selected materials with their counts and asks which to keep; a material that wasn't selected can be kept.
- The counts in the list use `Count(..., distinct=True)`, because two joins in one query multiply the rows.
- The admin's header, tab title and start page title are set once in `config/urls.py`.

### What was implemented

| File | What |
| --- | --- |
| `craft1/materials.py` | New: `merge()`. |
| `craft1/forms.py` | `MergeMaterialsForm`. |
| `craft1/admin.py` | `MaterialAdmin`: Crafts and Parts columns (sortable), the "Merge the selected materials into one" action with its confirmation step and messages. |
| `config/urls.py` | `site_header` "Indigenous Crafts Showcase Administration", `site_title` "Indigenous Crafts Showcase Admin", `index_title` "Crafts, moderation and users". |
| `craft1/test_material_merge.py` | New, 8 tests: staff only, counts, the first step, crafts and parts, a kept material that wasn't selected, nothing to merge, a missing choice, the filter afterwards. |
| `config/test_admin_site.py` | New, 3 tests: the site's name on the login and start pages, "View site". |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] In the admin: "woll" merged into "Wool"; the message names the crafts and parts updated; the Wool filter finds the craft
- [x] The live admin shows the site's name

## Entry 20: welcome section on the home page (#38)

- **Issue / branch:** #38 / `introductory-section`
- **How the AI was used:** first what the section should say, how to count the crafts, and how to let visitors hide it without the section flashing on the next visit; then snippets while building (the view, the template, the script, the styles, the tests).
- **AI output:** [ai-log/20-welcome-section-explanation.md](ai-log/20-welcome-section-explanation.md)

### Key points from the explanations

- The counts are of crafts that aren't hidden, the same for everyone, in one `aggregate()`; the line is left out when there are none.
- The last step depends on who is looking: a register link for visitors, an add-a-craft link for logged-in users.
- Hiding: a cookie, `intro_hidden=1`, one year, `SameSite=Lax`, `Secure` on HTTPS. The view reads it and renders the section with `hidden`, so it doesn't flash before a script could hide it. "What is this site?" brings it back and clears the cookie. The cookie holds only that choice.
- After hiding or showing, `map.invalidateSize()`, since Leaflet doesn't notice its box changed; focus moves to the button that appears.

### What was implemented

| File | What |
| --- | --- |
| `craft1/views.py` | `home`: the counts and the cookie. |
| `craft1/templates/craft1/home.html` | The welcome section, the "What is this site?" button and the script. |
| `craft1/static/craft1/style.css` | Styles for the section. |
| `craft1/test_home_intro.py` | New, 9 tests: the section for a new visitor, the counts, singular forms, no counts line, the two links, the cookie, another cookie value, no section on the list. |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] Hide, reload, "What is this site?", reload; logged in, the last step links to the form; no section on the list
- [x] The live home page shows the section with the counts and the four steps

## Entry 21: "Remove photo" in the craft form (#39)

- **Issue / branch:** #39 / `remove-photo`
- **How the AI was used:** first why a started photo row couldn't be undone and why emptying it is enough on the server; then snippets while building (the label, the script, the tests).
- **AI output:** [ai-log/21-remove-photo-explanation.md](ai-log/21-remove-photo-explanation.md)

### Key points from the explanations

- A completely empty extra row isn't "changed", so Django skips it. The button only has to clear the file, the alt text and the caption; no server logic changes.
- The button is on rows without a saved photo, shown only while the row has something in it; it listens to `input` and `change` (file inputs send `change`), and checks once on load for rows that come back filled after an error.
- Saved photos keep their checkbox, labelled "Remove this photo" in `BasePhotoFormSet.add_fields()`.

### What was implemented

| File | What |
| --- | --- |
| `craft1/templates/craft1/craft_form.html` | The button on new photo rows and its script. |
| `craft1/forms.py` | `BasePhotoFormSet.add_fields()`: the checkbox label. |
| `craft1/test_remove_photo.py` | New, 3 tests: the button on every new row, saved photos with the checkbox and no button, emptied rows skipped. |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] In the form: the button appears after choosing a file, clears the row and hides; the craft saves without that row; on the edit page the saved photo has the checkbox

## Entry 22: the report list opens the report (#40)

- **Issue / branch:** #40 / `report-fix`
- **How the AI was used:** why clicking a row in the admin's report list opened the craft, the two ways to fix it, and the snippet and tests.
- **AI output:** [ai-log/22-report-list-link-explanation.md](ai-log/22-report-list-link-explanation.md)

### Key points from the explanations

- Django links the first column of an admin list to the object. The "Reported" column held its own link to the item, so the links were nested and the browser followed the inner one.
- Showing the item's name as plain text keeps the list like every other admin list; the report page still links to the item in the admin and on the site. A different `list_display_links` would have put two different links side by side.

### What was implemented

| File | What |
| --- | --- |
| `moderation/admin.py` | `target_name` for the list; `target_link` stays on the report page. |
| `moderation/test_admin.py` | The list test expects no link to the craft; 2 new tests: the row links to the report, the report page links to the craft and the story. |

### Checked by

- [x] `python manage.py test moderation`: all tests pass
- [x] In the admin: clicking "Craft: …" in the list opens the report; "Reported" and "On the site" on the report page open the craft

## Entry 23: sample data fixes after the demo (#41)

- **Issue / branch:** #41 / `41-sample-data-fixes`
- **How the AI was used:** going through every sample craft for details that describe how it was made, other inconsistencies of the same kind, and how to get corrections onto a database that already has the sample crafts; then snippets while building (the update, removing unused materials, the tests).
- **AI output:** [ai-log/23-sample-data-fixes-explanation.md](ai-log/23-sample-data-fixes-explanation.md)

### Key points from the explanations

- Details describe the object; how it was made belongs in technique and tools. Four crafts had a detail that repeated or described the process (huipil, kente cloth, Bizen ware, kilim).
- "Sheep wool" split the Wool filter; tool names had plural and different-name duplicates.
- The loader only adds missing crafts, so `--update` updates sample crafts already loaded (details, technique, tools, size, materials of the craft and its parts, photo captions), only for sample contributors, and adds nothing. A replaced material that nothing uses any more is deleted. It counts only crafts that changed, so a second run says "Nothing to update".
- `build.sh` and the Docker entrypoint run it after the normal load, so every deploy brings the sample crafts in line with `crafts.json`; admin edits to those fields of sample crafts are reset.
- Tests on the real `crafts.json` keep the mistake from coming back.

### What was implemented

| File | What |
| --- | --- |
| `craft1/sample_data/crafts.json` | Details of the huipil, kente cloth, Bizen ware and kilim; "Wool" on the Chinchero textile; tool names singular, one name per tool (47 tools). |
| `craft1/sample.py` | `update_craft()`, `update()`, `update_summary()`. |
| `craft1/management/commands/load_sample_data.py` | `--update`. |
| `build.sh`, `docker/entrypoint.sh` | `load_sample_data --update` after the load. |
| `craft1/test_sample_data.py` | 8 new tests: 5 for `--update` (fields, parts and captions with an unused material removed; a material a real craft uses kept; real users' crafts untouched; a second run; nothing added), 3 on the real file (details, tool names, wool). |

### Checked by

- [x] `python manage.py test craft1.test_sample_data`: all tests pass
- [x] `load_sample_data --update` locally: "Updated 23 crafts, removed 1 unused material."; again: "Nothing to update"
- [x] The huipil shows its new detail; the Wool filter finds the Chinchero textile
- [x] Deploy log shows the update; live clean-up done in the admin (test craft, "material1", "Material2", "Pottery"); the live welcome section says 23 crafts from 13 countries; the Inuit caption is corrected

## Entry 24: search across everything on a craft page (#42)

- **Issue / branch:** #42 / `42-full-search`
- **How the AI was used:** first what to search and how much each field should count, why one stored search text instead of joins, accents and Turkish letters, typos, ranking, keeping the search text current, and where to say what matched; then snippets while building (normalizing, the search, the rebuild, the signals, the migration, the list, the tests).
- **AI output:** [ai-log/24-full-search-explanation.md](ai-log/24-full-search-explanation.md)

### Key points from the explanations

- Weighted full-text search: name (A); materials, parts, technique, tools, maker (B); details, category, country, region, contributor (C); description, how it was made, culture (D). The `simple` configuration, because names come from many languages; every word must match, the start of a word is enough.
- Two stored fields per craft, `search_vector` (GIN index) and `search_name`, so a search needs no joins.
- Accents and Turkish letters are removed in Python before indexing and before searching, so the `unaccent` extension isn't needed. Typos are matched against the name only, with `pg_trgm` word similarity.
- Ranking: name matches first, then the full-text rank (NULLs last), then similarity, then name.
- Signals rebuild a craft's search text when the craft, its parts, its materials, a material's name, its category or its contributor's name change; the rebuild uses `update()`, so it can't loop. Merging materials and moving crafts between categories rebuild explicitly, because they send no signals.
- The migration only fills `search_name`; `rebuild_search` builds the vectors and runs on every deploy, because a data migration can't safely use the current models.
- "Matched in …" for results whose name didn't match, at most two places, with the related rows prefetched so the query count stays the same.

### What was implemented

| File | What |
| --- | --- |
| `craft1/search.py` | New: `normalize()`, the weighted texts, `rebuild()`, `rebuild_all()`, `search()`, `matched_in()`. |
| `craft1/signals.py`, `craft1/apps.py` | New: the signals that keep the search text current, connected in `ready()`. |
| `craft1/models.py`, `craft1/migrations/0008_craft_search.py` | `search_name`, `search_vector` and its GIN index; the `pg_trgm` extension; `search_name` filled for existing crafts. |
| `config/settings.py` | `django.contrib.postgres` in `INSTALLED_APPS`. |
| `craft1/filters.py` | The search instead of matching the name. |
| `craft1/views.py`, `craft1/templates/craft1/craft_list.html` | "Matched in …" under the results. |
| `craft1/materials.py`, `craft1/categories.py` | Rebuild after merging materials and moving crafts. |
| `craft1/management/commands/rebuild_search.py` | New: rebuilds every craft. |
| `build.sh`, `docker/entrypoint.sh` | `rebuild_search` after the sample data. |
| `craft1/test_search.py` | New, 20 tests. |
| `craft1/tests.py` | The "part of the name" test searches "NATOLIAN KIL", since "ANATOL" now also matches the culture of the other test crafts. |

### Checked by

- [x] `python manage.py test`: all tests pass
- [x] `migrate` and `rebuild_search` locally
- [x] In the list: "spruce" (with "Matched in part: Soundboard (Spruce)"), "kutahya", "kilm", "backstrap", "aylin"; the map shows the same crafts
- [x] Deploy log shows the migration and "Rebuilt the search text of 23 crafts."; "spruce" works on the live list

## Entry 25: type-to-search filter lists (#43)

- **Issue / branch:** #43 / `43-searchable-filters`
- **How the AI was used:** first why a library rather than our own combobox or a datalist, how to load it like Bootstrap, and how to keep it a progressive enhancement; then snippets while building (the template lines with the integrity hashes, the setup script, the tests).
- **AI output:** [ai-log/25-searchable-filters-explanation.md](ai-log/25-searchable-filters-explanation.md)

### Key points from the explanations

- A select you can type into is an ARIA combobox; Tom Select does it accessibly, keeps the original select in sync, has a Bootstrap 5 theme, and will be reused in #46. A datalist would send the option's text instead of its id.
- Loaded from jsDelivr like Bootstrap (TD-09): one pinned version (2.6.2) with SHA-384 integrity hashes of the exact files; only on the pages with filters.
- The search box is inside the opened list (`dropdown_input` plugin), so the current choice ("All materials") doesn't have to be deleted before typing.
- The form still sends the same parameters; without JavaScript or the CDN the plain selects stay. The empty choice stays selectable and the whole list is shown.
- Django's test client doesn't run JavaScript, so the tests check what the server sends; typing, the keyboard and axe are checked by hand.

### What was implemented

| File | What |
| --- | --- |
| `craft1/templates/craft1/_filters.html` | Tom Select's script and Bootstrap 5 theme from jsDelivr with integrity hashes, and the setup script. |
| `craft1/static/craft1/searchable-select.js` | New: turns every `select[data-searchable]` into a Tom Select. |
| `craft1/static/craft1/style.css` | The highlighted option in the dropdown in the site's brown with white text, the current choice in sand, so both stand out from the white list. |
| `craft1/filters.py` | `data-searchable` on the four filter selects. |
| `craft1/test_searchable_filters.py` | New, 5 tests: the four lists marked, the files with integrity hashes on the map and the list, not on the craft page, the setup script exists, the same parameters still filter. |
| `craft1/tests.py` | The Bootstrap test checks its two hashes by value instead of counting all hashes on the page. |

### Checked by

- [x] `python manage.py test`: all tests pass
- [X] Clicking the material filter and typing "wo" right away shows Wool and Wood; choosing one and pressing Apply filters the list and the map
- [X] Keyboard only: tab into a filter, type, arrow keys, Enter, Escape
- [X] axe on the map and the list: no serious or critical issues
- [X] With JavaScript off, the plain selects still work

## Entry 26: measurements with units (#44)

- **Issue / branch:** #44 / `44-measurements`
- **How the AI was used:** first why a table of measurements rather than size columns, how to store and show units, where the rules go, and what else touches a craft (admin, search, sample data); then snippets while building (the conversion, the model and its constraints, the form and formset, the unit script, the craft page, the loader, the tests).
- **AI output:** [ai-log/26-measurements-explanation.md](ai-log/26-measurements-explanation.md)

### Key points from the explanations

- One `Measurement` row per measurement (kind, value, unit, approximate), because the dimensions that apply differ per craft. The value is stored in one base unit (mm or g) as a decimal, the typed unit is kept for showing it.
- The rules (above zero, a unit that fits the kind, each kind once) are in the form for readable errors and in the database as constraints. A unit error in the form keeps the matching constraint from reporting it a second time.
- The formset checks for the same kind twice before Django's own unique check, so the message names the kind instead of Django's general "Please correct the duplicate data".
- The form converts to the base unit before model validation and shows the typed unit on edit; the unit list is grouped and a short script disables units that don't fit the kind.
- The free-text size stays as "Size notes".
- The admin, the search text and the sample loader (with `--update`) handle measurements too.

### What was implemented

| File | What |
| --- | --- |
| `craft1/units.py` | New: units per kind, `to_base()`, `from_base()`, `plain()`. |
| `craft1/models.py`, `craft1/migrations/0009_measurement.py` | `Measurement` with its kinds, units and three constraints; `unit_error()`. |
| `craft1/forms.py` | `MeasurementForm`, `BaseMeasurementFormSet`, `MeasurementFormSet`; "Size notes" label and help text. |
| `craft1/views.py` | The measurements formset in the craft form; measurements on the craft page in the order of the kinds. |
| `craft1/templates/craft1/craft_form.html` | The measurements section and the unit script. |
| `craft1/templates/craft1/craft_detail.html` | "Measurements" and "Size notes". |
| `craft1/admin.py` | `MeasurementInline` on the craft page. |
| `craft1/search.py`, `craft1/signals.py` | Measurements in the search text; rebuilt when one is saved or deleted. |
| `craft1/sample.py`, `craft1/management/commands/load_sample_data.py` | Checking, loading and updating `measurements`. |
| `craft1/sample_data/crafts.json` | Measurements for the kilim, the Kütahya plate, the Gaziantep tray, the alebrije and the retablo; size text kept only for the retablo ("measured with the doors open"). |
| `craft1/test_measurements.py` | New, 14 tests. |
| `craft1/test_craft_form.py` | The form test data includes the measurements management form. |

### Checked by

- [x] `python manage.py migrate`, `load_sample_data --update`, `rebuild_search`
- [x] `python manage.py test`: all tests pass
- [x] Adding a craft with "diameter 40 cm, approximate" and "weight 1.2 kg": the page shows "Diameter: about 40 cm" and "Weight: 1.2 kg"
- [x] Choosing Weight disables the length units; the same kind twice, a negative number and a weight in cm are refused with a clear error
- [x] Editing shows the values as typed; removing one works
- [x] The kilim shows its length and width; the live site after the deploy too

## Entry 27: year made with precision (#45)

- **Issue / branch:** #45 / `45-year-made`
- **How the AI was used:** first how to describe every kind of date with two years and a precision, where the rules go, how the form handles a century, and how to move the existing years; then snippets while building (the date helpers, the model fields and rules, the migration, the form and its script, the loader, the tests).
- **AI output:** [ai-log/27-year-made-explanation.md](ai-log/27-year-made-explanation.md)

### Key points from the explanations

- A precision (exact, around, between, century, unknown, or not given) and two years cover every case. A century is stored as its first and last year, so all precisions stay comparable as years.
- The rules live in `Craft.clean()`, shared by the form and the admin: unused years are cleared, each precision needs its years, no future years; detail errors and year errors are reported together. The database refuses a second year before the first.
- The field is called "Date made", because a range or a century is more than a year.
- The form has a "Century" number that becomes the two years, a script that shows only the fields the precision needs, and one error message for a missing century instead of two.
- A migration copies every `year_made` into "exact" and removes the old field; the sample data and loader use the new fields.

### What was implemented

| File | What |
| --- | --- |
| `craft1/dates.py` | New: `century_years()`, `century_of()`, `ordinal()`, `describe()`, `normalize()`, `problems()`. |
| `craft1/models.py`, `craft1/migrations/0010_year_made_precision.py` | `year_precision`, `year_from`, `year_to` instead of `year_made`; `date_made`; the year rules in `clean()`; the `craft_year_range` constraint; the existing years copied as "exact". |
| `craft1/forms.py` | The year fields, the "Century" field and its cleaning, labels and help texts; the future-year check moved to the model. |
| `craft1/templates/craft1/craft_form.html` | The year fields and the script that shows the ones the precision needs. |
| `craft1/templates/craft1/craft_detail.html` | "Date made" from `date_made`. |
| `craft1/admin.py` | The three year fields in the craft admin. |
| `craft1/search.py` | The year made in the search text. |
| `craft1/sample.py`, the command, `craft1/sample_data/crafts.json` | The new fields checked, loaded and updated; the Inuit carving (1989) and the Chinchero textile (2021) as exact years. |
| `craft1/test_year_made.py` | New, 10 tests. |
| `craft1/test_craft_form.py` | The form test data and the future-year test use the new fields. |

### Checked by

- [x] `python manage.py migrate`: the existing years become exact years; the Inuit carving shows 1989
- [x] `python manage.py test`: all tests pass
- [x] In the form, "Date made": choosing each precision shows only its fields; "around 1950", "1920 to 1940" and "19th century" save and show as "c. 1950", "1920–1940" and "19th century"
- [x] A second year before the first, a future year and a missing century are refused with a clear message
- [x] Editing a craft from the 19th century shows 19 under "Century"

## Entry 28: techniques, tools and materials with descriptions, and material groups (#46)

- **Issue / branch:** #46 / `46-glossary`
- **How the AI was used:** first how to handle "wood" next to "birch wood" (three options compared; one level of "kind of", set by admins, was chosen), then how to turn the free-text technique and tools into lists, where descriptions are shown and how the glossary avoids showing hidden crafts; then snippets while building (the models and migrations, the general merge, the form fields with suggestions, the grouped checklist, the filter, the search text, the popovers, the glossary view, the sample glossary, the tests).
- **AI output:** [ai-log/28-glossary-explanation.md](ai-log/28-glossary-explanation.md)

### Key points from the explanations

- Techniques and tools become shared lists like materials, so the same tool has one name, can be explained once and can be merged; the old text is split on commas by a data migration, and the same name in another case becomes one entry.
- A material can be a kind of one broader material. One level is enough for the sample data and keeps the filter to one extra lookup; contributors keep choosing the most specific material, and only admins set groups, so a typed material is never put in the wrong group.
- Filtering by a broader material includes its kinds, and the search text includes the broader material's name.
- Descriptions are shown in a popover opened by click or keyboard and closed with Escape, and on a glossary page that lists only entries and crafts the visitor can see.
- The sample loader only fills in empty descriptions and missing groups, so the admin's changes survive the next deploy.

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py` | `Term` (abstract: description, name clean-up), `Technique`, `Tool`; Material `description` and `parent` ("kind of") with its rules in `clean()` and the `material_not_kind_of_itself` constraint; `Material.objects.grouped()`; `Craft.techniques` and `Craft.tools`; `with_material()` includes kinds. |
| `craft1/migrations/0011_…`, `0012_…`, `0013_…` | The new models and fields; the technique and tools text turned into entries; the old fields removed. |
| `craft1/terms.py`, `craft1/materials.py` | One `merge()` for materials, techniques and tools; merged kinds moved to the kept material or its group. |
| `craft1/forms.py` | `TermNamesField` ("Techniques", "Tools", with the names as suggestions), `get_or_create_terms()`, the grouped material checklist, `merge_form()`. |
| `craft1/filters.py` | The material list with broader materials and their kinds indented. |
| `craft1/search.py`, `craft1/signals.py` | Technique and tool names and the broader material in the search text and in "Matched in"; rebuilt when they change. |
| `craft1/views.py`, `craft1/urls.py` | The glossary page; the new prefetches on the craft page and the list. |
| Templates, `searchable-select.js`, `style.css` | Popovers on the craft page, the glossary page, the grouped checklist and the suggestions in the form, the footer link. |
| `craft1/admin.py` | Technique and tool admins with merge; "Kind of", the group filter and the description in the material admin. |
| `craft1/sample.py`, the command, `crafts.json` | The `glossary` section with every description and the groups, checked and applied on load and update. |
| `craft1/test_glossary.py` | New, 40 tests. |
| `craft1/test_craft_form.py`, `test_search.py`, `test_sample_data.py` | The new fields. |

### Checked by

- [x] `python manage.py migrate`: the techniques and tools of the existing crafts become entries
- [x] `python manage.py test`: all tests pass
- [x] Filtering by Wood shows the five wooden sample crafts; searching "wood" finds the bağlama through its soundboard
- [x] In the form, typing "Saw" suggests "saw" and uses it; the materials show Wood with its kinds under it
- [x] On a craft page the popover opens with the mouse and the keyboard and closes with Escape
- [x] `/glossary/` lists each entry once; a hidden craft is not shown to visitors
- [x] Merging two tools in the admin moves their crafts; a new material appears under "No group yet"

## Entry 29: profile pages and People search (#47)

- **Issue / branch:** #47 / `47-profiles`
- **How the AI was used:** first what a profile shows to whom, how to keep hidden content and stories on hidden crafts out, how to page two lists on one page, and how a "People" search fits next to the craft search; then snippets while building (the view, the shared card and pagination templates, the people search with `unaccent`, the profile link filter, the tests).
- **AI output:** [ai-log/29-profiles-explanation.md](ai-log/29-profiles-explanation.md)

### Key points from the explanations

- A profile at `/users/<username>/` lists the person's crafts and stories through the same `visible_to()` rules as the rest of the site; a story is only listed when its craft is visible too.
- The owner (and staff) also see hidden items with the reason; only the owner gets edit links.
- Crafts and stories are paged separately (`page` and `stories_page`), each link keeping the other.
- Contributor names link to the profile; a deleted user stays "deleted user" without a link.
- "People" is a second tab of the search: people with at least one craft or story the viewer can see, matched by name or username with accents ignored (PostgreSQL `unaccent`).

### What was implemented

| File | What |
| --- | --- |
| `craft1/views.py`, `craft1/urls.py` | The `profile` view; the craft list with the Crafts and People tabs. |
| `craft1/people.py` | New: `contributors()` and `search_people()`. |
| `craft1/migrations/0014_unaccent.py` | The `unaccent` extension. |
| `craft1/templatetags/people.py` | `profile_link`. |
| `profile.html`, `_craft_card.html`, `_pagination.html` (new), `craft_list.html`, `craft_detail.html`, `templates/base.html`, `style.css` | The profile page, the shared card and pagination, the tabs, the links, "My profile" in the account menu, "Search crafts and people" in the header search; in the craft form the kinds of a material are folded under it until "Show kinds" is pressed or the material is ticked. |
| `craft1/test_profiles.py` | New, 17 tests. |

### Checked by

- [ ] `python manage.py migrate`: the `unaccent` extension is created
- [ ] `python manage.py test`: all tests pass
- [ ] A visitor sees only visible crafts and stories on a profile; the owner also sees hidden ones with the reason and edit links
- [ ] Searching "Aylin" and opening "People" finds Aylin Demir; "lucia" finds Lucía Herrera
- [ ] Craft and story authors link to the profile; "My profile" is in the account menu
- [ ] An unknown username gives the 404 page

## Entry 30: following users and the feed (#48)

- **Issue / branch:** #48 / `48-follow-feed`
- **How the AI was used:** first how to store follows, how the feed combines crafts and stories in one newest-first list that can be paged, and how hidden content is kept out of every feed; then snippets while building (the model and its constraints, the follow and unfollow views, the feed query and loading, the templates, the tests).
- **AI output:** [ai-log/30-follow-feed-explanation.md](ai-log/30-follow-feed-explanation.md)

### Key points from the explanations

- A `Follow` row per follower and followed user; the database refuses following twice and following yourself, and the view says so in a message.
- Follow and Unfollow are POST forms with CSRF on the profile; visitors get "Log in to follow". The profile shows the follower and following counts.
- The feed is one query: the followed users' crafts and stories as rows (id, date, kind) joined with `UNION ALL`, ordered newest first and paged; only the rows of the page are then loaded as crafts and stories.
- Hidden crafts, hidden stories and stories on hidden crafts are left out for everyone, staff included, since a feed is never the place to moderate.

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py`, `craft1/migrations/0015_follow.py` | `Follow` with `follow_once` and `follow_not_self`. |
| `craft1/feed.py` | New: `feed_rows()` and `load_items()`. |
| `craft1/views.py`, `craft1/urls.py` | `follow`, `unfollow`, `feed`; the profile's counts and button. |
| `profile.html`, `feed.html` (new), `templates/base.html`, `style.css` | The button and counts, the feed page, "Feed" in the header. |
| `craft1/admin.py` | Follows listed in the admin. |
| `craft1/test_follow.py` | New, 16 tests. |

### Checked by

- [ ] `python manage.py migrate`: the follow table is created
- [ ] `python manage.py test`: all tests pass
- [ ] Following Aylin from her profile shows her new craft at the top of the feed
- [ ] A hidden craft or story of a followed user doesn't appear in the feed
- [ ] Following twice or yourself is refused; unfollowing removes their items
- [ ] Visitors are sent to log in from the feed and the follow button

## Entry 31: comments (#49)

- **Issue / branch:** #49 / `49-comments`
- **How the AI was used:** first how comments differ from stories, how they fit into the existing hiding and reporting, and how the report rule "exactly one target" grows to three; then snippets while building (the model and migrations, the views and the craft page section, the report page and admin changes, the tests).
- **AI output:** [ai-log/31-comments-explanation.md](ai-log/31-comments-explanation.md)

### Key points from the explanations

- A story is what a craft means to someone, one per user; a comment is a short question or addition, as many as needed, up to 1000 characters.
- Comments are user content, so they get `is_hidden`, `hidden_reason` and `visible_to()` like stories: the author and staff see a hidden comment with the reason, others don't.
- A report now has exactly one of craft, story or comment, in the database and in `clean()`; one open report per user per comment; the report list, its links and the hide, delete and dismiss actions work for comments too.
- Comments go with the craft and with the author's account; their reports go with them.
- An invalid comment shows the craft page again with the error and the text kept.

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py`, `craft1/migrations/0016_comment.py` | `Comment`. |
| `moderation/models.py`, `moderation/migrations/0002_report_comment.py` | `Report.craft_comment`, the three-target constraint, one open report per comment. |
| `moderation/services.py`, `moderation/admin.py` | Comments as report targets: labels, links, hide, delete, dismiss. |
| `craft1/views.py`, `craft1/urls.py`, `craft1/forms.py` | `comment_add`, `comment_delete`, `CommentForm`; the craft page with its comments. |
| `moderation/views.py`, `moderation/urls.py`, `report_form.html` | The report page for comments. |
| `craft_detail.html`, `comment_confirm_delete.html` (new) | The comments section and the delete page. |
| `craft1/admin.py` | Comment admin with its reports, hide and unhide. |
| `craft1/test_comments.py` | New, 19 tests. |

### Checked by

- [ ] `python manage.py migrate`: the comment table and the report changes are applied
- [ ] `python manage.py test`: all tests pass
- [ ] A comment appears under the craft with the author's name and date; empty or too long comments are refused and the text kept
- [ ] A reported comment can be hidden from the admin; the author sees it with the reason, others don't
- [ ] The author can delete their own comment; others can report it

## Entry 32: following a craft (#50)

- **Issue / branch:** #50 / `50-follow-craft`
- **How the AI was used:** first what following a craft means when a craft doesn't post anything, what counts as a "meaningful change", and how the feed grows to four kinds of items without showing one twice; then snippets while building (the model and field, the change check in the craft form, the follow views, the feed query, the templates, the tests).
- **AI output:** [ai-log/32-follow-craft-explanation.md](ai-log/32-follow-craft-explanation.md)

### Key points from the explanations

- Following a craft means seeing what happens to it: new stories, new comments, and meaningful changes by its contributor, in the same feed as the people you follow.
- A meaningful change is a new description, different materials, added or removed photos, or changed parts, made in the craft form; it sets `changed_at`. A typo fix in the name or a new alt text doesn't.
- The feed is still one `UNION ALL` of rows (id, date, kind), now with comments and updates; stories come from one query for both followed people and followed crafts, so a story is shown once. Your own stories and comments aren't shown back to you.
- Hidden crafts, stories and comments never appear; a followed craft that gets hidden drops out with everything on it.
- The craft page shows how many people follow it, not who.

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py`, `craft1/migrations/0017_craftfollow_changed_at.py` | `CraftFollow` (`craft_follow_once`), `Craft.changed_at`. |
| `craft1/views.py`, `craft1/urls.py` | `craft_follow`, `craft_unfollow`, `changed_meaningfully()` in the craft form, the follower count on the craft page. |
| `craft1/feed.py` | Stories, comments and updates of followed crafts. |
| `craft_detail.html`, `feed.html` | The Follow / Following button and count; the comment and update items. |
| `craft1/admin.py` | Craft follows listed in the admin. |
| `craft1/test_craft_follow.py` | New, 20 tests. |

### Checked by

- [ ] `python manage.py migrate`: the new table and field are added
- [ ] `python manage.py test`: all tests pass
- [ ] A new comment on a followed craft appears in the feed
- [ ] Adding a photo shows "updated" in followers' feeds; fixing a typo in the name doesn't
- [ ] A followed craft that gets hidden drops out of the feed
- [ ] The craft page shows the number of followers only

## Entry 33: appreciate a craft (#51)

- **Issue / branch:** #51 / `51-appreciate`
- **How the AI was used:** first why "appreciate" instead of a star rating, and how to count appreciations on the list without a query per card; then snippets while building (the model, the views and button, the count as a subquery, the tests).
- **AI output:** [ai-log/33-appreciate-explanation.md](ai-log/33-appreciate-explanation.md)

### Key points from the explanations

- The demo feedback asked for ratings; a score on someone's cultural heritage reads badly, so a user can only appreciate a craft, once, and take it back.
- One `Appreciation` row per user and craft; the database refuses a second one. Contributors can't appreciate their own crafts; visitors are asked to log in.
- The button is a POST form, so it works without JavaScript; the page comes back to the button.
- The list and the profile get the count from one subquery per page, not one query per card.

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py`, `craft1/migrations/0018_appreciation.py` | `Appreciation` (`appreciate_once`); `CraftQuerySet.with_appreciations()`. |
| `craft1/views.py`, `craft1/urls.py` | `appreciate`, `unappreciate`; the count on the craft page, the list and the profile. |
| `craft_detail.html`, `_craft_card.html` | The button and count; the count on the cards. |
| `craft1/admin.py` | Appreciations listed in the admin. |
| `craft1/test_appreciate.py` | New, 10 tests. |

### Checked by

- [ ] `python manage.py migrate`: the appreciation table is created
- [ ] `python manage.py test`: all tests pass
- [ ] Appreciating twice keeps one; taking it back lowers the count
- [ ] Visitors are asked to log in; owners can't appreciate their own craft
- [ ] The cards in the list show the count

## Entry 34: activity for owners (#52)

- **Issue / branch:** #52 / `52-activity`
- **How the AI was used:** first which events an owner needs to hear about, where they are written so no action is missed, and how the unread count can sit in the menu without slowing every page; then snippets while building (the model, the recording helpers, the hooks in the moderation services and views, the profile section, the context processor, the tests).
- **AI output:** [ai-log/34-activity-explanation.md](ai-log/34-activity-explanation.md)

### Key points from the explanations

- An `Activity` row is written for the owner when an admin hides or shows their craft, story or comment (with the reason), and when someone comments on their craft, appreciates it, follows it or follows them.
- All events go through one helper that skips your own actions on your own content (a staff member hiding their own craft, a comment on your own craft).
- Events are written where the action happens: in the moderation services for hiding and showing, in the views for comments, appreciations and follows, and only when something new was created, so pressing twice gives one event.
- The owner's profile lists the events newest first with the reason; opening it marks them read. The account menu shows the unread count, counted only when the menu is drawn.
- Nobody else sees a person's activity, staff included. The site sends no email.

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py`, `craft1/migrations/0019_activity.py` | `Activity` (user, kind, text, reason, link, created, read). |
| `craft1/activity.py` | New: `record()` and one helper per event. |
| `moderation/services.py`, `moderation/admin_actions.py` | Hiding and showing write the events; the admin passes who did it. |
| `craft1/views.py` | Events for comments, appreciations and follows; the activity list on the profile, marked read when opened. |
| `craft1/context_processors.py`, `config/settings.py` | The unread count for the menu. |
| `profile.html`, `templates/base.html`, `style.css` | The activity section; the count and "Activity" in the account menu. |
| `craft1/admin.py` | Activities listed (read only). |
| `craft1/test_activity.py` | New, 14 tests. |

### Checked by

- [ ] `python manage.py migrate`: the activity table is created
- [ ] `python manage.py test`: all tests pass
- [ ] Hiding a craft in the admin creates a "hidden" event with the reason for its owner
- [ ] Only the owner sees their activity
- [ ] No event for your own actions on your own content
- [ ] The account menu shows the unread count, which goes away after opening the activity

## Entry 35: collections (#53)

- **Issue / branch:** #53 / `53-collections`
- **How the AI was used:** first how a collection stores its crafts with the date added, who may see and change it, and how hidden crafts inside a public collection are handled; then snippets while building (the models and migration, the save form, the collection page and its owner actions, the profile list, the tests).
- **AI output:** [ai-log/35-collections-explanation.md](ai-log/35-collections-explanation.md)

### Key points from the explanations

- A `Collection` (owner, name, public, created) holds crafts through `CollectionItem`, which keeps the date each craft was added; a name is used once per owner in any case, and a craft once per collection.
- "Save to a collection" on the craft page picks one of your collections or makes a new one by name; typing an existing name in another case uses it.
- A private collection gives 404 to everyone but its owner. Only the owner can rename it, make it public or private, remove crafts or delete it; others get 403 on a public one and 404 on a private one.
- Inside a collection, crafts go through `visible_to()`, so a hidden craft is only shown to its owner and staff, and the counts on the profile leave hidden crafts out.
- Public collections are listed on the profile; the owner also sees the private ones, marked "Private".

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py`, `craft1/migrations/0020_collection.py` | `Collection`, `CollectionItem`, their constraints. |
| `craft1/forms.py` | `CollectionForm`, `SaveToCollectionForm`. |
| `craft1/views.py`, `craft1/urls.py` | Saving from the craft page; the collection page, rename, remove, delete; the collections on the profile. |
| `craft_detail.html`, `collection_detail.html` and `collection_confirm_delete.html` (new), `profile.html`, `templates/base.html` | The save box, the collection pages, the profile list, "My collections" in the menu. |
| `craft1/admin.py` | Collections with their crafts in the admin. |
| `craft1/test_collections.py` | New, 16 tests. |

### Checked by

- [ ] `python manage.py migrate`: the collection tables are created
- [ ] `python manage.py test`: all tests pass
- [ ] A craft saved to "Lesson: Türkiye" appears in that collection
- [ ] A private collection gives 404 to everyone but its owner
- [ ] Only the owner can change a collection
- [ ] Public collections show on the profile; hidden crafts only for those who may see them

## Entry 36: related crafts (#54)

- **Issue / branch:** #54 / `54-related-crafts`
- **How the AI was used:** first how to rank related crafts by what they share and keep it to one database query, and how hidden crafts are kept out; then snippets while building (the scoring query, the labels, the section on the craft page, the tests).
- **AI output:** [ai-log/36-related-crafts-explanation.md](ai-log/36-related-crafts-explanation.md)

### Key points from the explanations

- A craft is related when it shares at least one technique, tool or material. The score is 10 points per shared technique, 3 per shared tool and 2 per shared material, plus 1 for the same country, so the same technique in another place comes first.
- The scores are counted in the database in one query, ordered and cut to six; ties go by name.
- Each related craft says what it shares ("Same technique: backstrap weaving", "Tools: backstrap loom, pick", "Also from Peru").
- Hidden crafts are never shown as related, except to their own contributor; staff don't see them here either.
- Nothing is shown when no craft shares anything.

### What was implemented

| File | What |
| --- | --- |
| `craft1/related.py` | New: `related_crafts()` and the labels. |
| `craft1/views.py` | The related crafts on the craft page. |
| `craft_detail.html`, `_craft_card.html` | The "Related crafts" section; what they share on the cards. |
| `craft1/test_related.py` | New, 7 tests. |

### Checked by

- [ ] `python manage.py test`: all tests pass
- [ ] The huipil shows the Chinchero textile (both backstrap weaving on a backstrap loom) before crafts that only share a material
- [ ] Hidden crafts are never shown as related to other users
- [ ] At most six, each once; nothing shown when there are no matches

## Entry 37: search this map area (#55)

- **Issue / branch:** #55 / `55-map-area-search`
- **How the AI was used:** first how an area search could reveal where a region-only craft really is and how stored public coordinates prevent it, how the area travels between the map and the list, and what to do at the date line; then snippets while building (the fields and migration, the filter, the map script, the tests).
- **AI output:** [ai-log/37-map-area-explanation.md](ai-log/37-map-area-explanation.md)

### Key points from the explanations

- Filtering on the exact coordinates would let someone shrink the box step by step around a region-only craft until they find its real place. So each craft stores its public point (the rounded one for region-only crafts, the same as on the map) and the area filter uses only that.
- The public point is set every time a craft is saved; a migration fills it for existing crafts.
- The area is a `bbox` parameter (south, west, north, east) in the shared filters, so the map data and the list use the same filter, and the Map/List switch and the other filters keep it. A broken area is ignored.
- "Search this area" appears above the map, in the middle of the toolbar, after the map is moved or zoomed; the map opens on the chosen area, and the page says when an area is active, with a link to show all areas.
- An area across the date line (west greater than east) is handled; a view wider than the whole world searches everywhere.

### What was implemented

| File | What |
| --- | --- |
| `craft1/models.py`, `craft1/migrations/0021_craft_public_location.py` | `public_latitude`, `public_longitude` set on save with `public_point()`; an index; existing crafts filled. |
| `craft1/filters.py` | The `bbox` field, its checks and `in_area()`. |
| `craft1/views.py`, `_filters.html` | The area kept as a hidden field; "Only crafts in the chosen map area" with "Show all areas". |
| `home.html`, `style.css` | The "Search this area" button in the middle of the toolbar above the map, and opening the map on the area. |
| `craft1/test_map_area.py` | New, 10 tests. |

### Checked by

- [ ] `python manage.py migrate`: the public points are filled for existing crafts
- [ ] `python manage.py test`: all tests pass
- [ ] Zooming to Mexico and pressing "Search this area" shows only crafts in the box, on the map and in the list
- [ ] A box that contains a region-only craft's exact point but not its rounded point does not return it
- [ ] Combined with the other filters, the map and the list agree

## Entry 38: admin in the site's style, with a "needs attention" box (#56)

- **Issue / branch:** #56 / `56-admin-theme`
- **How the AI was used:** first how to restyle the Django admin without copying its templates (its CSS variables, light and dark themes), how to check the colours against WCAG AA, and where the "Needs attention" box gets its numbers; then snippets while building (the colour file, the template overrides, the template tag, the tests with a contrast check).
- **AI output:** [ai-log/38-admin-theme-explanation.md](ai-log/38-admin-theme-explanation.md)

### Key points from the explanations

- The admin is coloured through its own CSS variables in one file, loaded after Django's: the site's dark brown header with the gold name, brown buttons, module headings and links, a warm off-white page; a dark brown theme for the dark mode, following the same three cases as Django (light, dark, the computer's setting).
- No Django template is copied: `admin/base_site.html` only adds the colour file, and the start page uses its own template that extends Django's and adds the box above the app list.
- Every text colour is checked against its background with the WCAG formula in a test, at least 4.5:1, in both themes.
- "Needs attention" shows the number of open reports and of category suggestions to review, each linked to the filtered list, and only to staff allowed to see them; with nothing waiting it says so.

### What was implemented

| File | What |
| --- | --- |
| `craft1/static/craft1/admin.css` | New: the admin colours for light and dark, and the box style. |
| `templates/admin/base_site.html`, `templates/admin/craft_index.html` | New: the colour file on every admin page; the box on the start page. |
| `config/urls.py` | The start page template. |
| `craft1/templatetags/admin_attention.py` | New: `needs_attention`. |
| `craft1/test_admin_theme.py` | New, 8 tests. |

### Checked by

- [ ] `python manage.py test`: all tests pass
- [ ] The admin header and buttons use the site's colours, in light and dark mode
- [ ] With two open reports the box says 2 and links to the open reports
- [ ] The box shows nothing to do when nothing is waiting
- [ ] axe on the admin start page and a list: no contrast issues

## Entry 39: banning users (#57)

- **Issue / branch:** #57 / `57-ban-users`
- **How the AI was used:** first where the ban is stored, how a ban reaches a user who is already logged in, how the login tells a banned user why without helping someone guess passwords, and how a banned user can reach the moderators on a site without email; then snippets while building (the models and migration, the admin actions, ending sessions, the login and suspended page, the tests).
- **AI output:** [ai-log/39-ban-users-explanation.md](ai-log/39-ban-users-explanation.md)

### Key points from the explanations

- The ban is kept on a `Profile` per user (banned, reason, when, by whom), created when needed.
- Staff ban from the user list in the admin with a reason on a confirmation page, and lift the ban there too. Staff accounts and your own can't be banned; they are skipped with a message.
- Banning deletes the user's sessions, so a logged-in user is logged out on their next request.
- Only the right password leads to the "Account suspended" page with the reason; a wrong password gives the normal login error, so the page doesn't tell others which accounts are banned.
- The suspended page has a form to write to the moderators; the messages (at most three unhandled ones) are listed in the admin with the sender, the reason for the ban and whether they are still suspended, and the ban can be lifted from there. Unhandled messages are counted in the admin's "Needs attention" box ("n messages from banned accounts"). The user's crafts and stories stay as they are.
- The suspended page closes as soon as someone logs in on the same browser: a successful login forgets the banned account, and a logged-in user is sent to the home page, so nobody can write in the banned user's name.

### What was implemented

| File | What |
| --- | --- |
| `accounts/models.py`, `accounts/migrations/0001_initial.py` | New: `Profile` with the ban fields, `ModeratorMessage`. |
| `accounts/bans.py` | New: `can_ban()`, `active_ban()`, `end_sessions()`, `ban()`, `lift()`. |
| `accounts/admin.py` | New: the user admin with "Ban the selected users", "Lift the ban", a "suspended" filter and a sortable column; moderator messages with the sender, the reason, a sortable "Still suspended" column and filter, and "Lift the ban of the senders and mark as handled". |
| `accounts/views.py`, `accounts/urls.py`, `accounts/forms.py`, `suspended.html` (new) | The login check, the suspended page and its contact form. |
| `craft1/templatetags/admin_attention.py`, `templates/admin/craft_index.html` | Unhandled messages from banned accounts in "Needs attention". |
| `accounts/test_bans.py` | New, 16 tests; one more in `craft1/test_admin_theme.py`. |

### Checked by

- [ ] `python manage.py migrate`: the profile and message tables are created
- [ ] `python manage.py test`: all tests pass
- [ ] A banned user who is logged in is logged out on their next request
- [ ] A banned user can't log in and sees the reason and the contact form; a wrong password still shows the normal error
- [ ] Their crafts and stories stay visible
- [ ] Lifting the ban lets them log in again
- [ ] After a banned login, logging in as someone else on the same browser closes the suspended page
- [ ] Lifting the ban from a moderator message lets the sender log in and marks their messages as handled
- [ ] "Needs attention" shows "n messages from banned accounts" and links to the unhandled ones
