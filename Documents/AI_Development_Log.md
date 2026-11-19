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

### Added myself (not asked from the AI)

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


### Added myself (not asked from the AI)

- `craft1/tests.py`: 13 new tests (27 in total).
  - Attribute validation: valid and empty attributes, a list, a number value, a nested object, an empty name or value, too long, too many.
  - Part names: unique per craft ignoring case, allowed on different crafts.
  - `with_material()`: finds a material that is only in a part, returns a craft once even when two parts match, and doesn't return crafts without the material.
- The tests call `full_clean()`, since `clean()` doesn't run on a plain `save()` (the AI's note was right about that).

### Checked by

- [ ] `python manage.py makemigrations craft1` (0003), then `migrate`
- [ ] `python manage.py test craft1`: all tests pass
- [ ] Admin: a craft with two parts (each with materials) and attributes; trying "Handle" and "handle" on the same craft; save attributes as a list or with a number value and check the error is shown in the form
