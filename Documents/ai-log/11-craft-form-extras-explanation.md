# AI output 11: add and edit a craft, extras (#26)

The AI assistant's explanations and code snippets for #26, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 11.

# Part 1: what the issue needs

## 1. Same form, more pieces

Everything here goes into the form from #25: the craft form gets three fields (colours, other materials, a suggested category), and three more lists of rows join the photos (parts, details, sources). The view validates all of them, saves them in one transaction, and the error summary lists the errors of all of them. Nothing changes about who may open the form.

All of it is optional. The basic craft from #25 still saves without touching any of the new parts.

## 2. Colours with swatches

`colors` is a normal many-to-many field, so add it to `fields` with a `CheckboxSelectMultiple` widget. To draw a swatch next to each name, loop over the field in the template: `{% for choice in form.colors %}` gives one checkbox at a time, with `choice.tag` (the input), `choice.id_for_label` and `choice.choice_label`. The Color object itself is in `choice.data.value.instance`, which gives the hex.

The swatch is decoration: `aria-hidden="true"`, and the colour's **name** is the label. Colour alone never carries the meaning (someone who can't tell red from green still reads "Red"). The hex is safe inside `style=""` because the model's check constraint only allows `#rrggbb`.

## 3. Materials that aren't in the list yet

A text field "Other materials", comma separated. When saving:

- split on commas, trim, collapse double spaces, drop empty bits and duplicates (compare with `casefold()`)
- for each name, look for an existing material with `name__iexact`. Use it if found, create it otherwise. That's how "wool" ends up as the existing "Wool" instead of a second material. The model's case-insensitive unique constraint would refuse the duplicate anyway, but with an error instead of just using it
- check the length (the model allows 50) while cleaning, so it's a form error and not a database error

The many-to-many can only be set after the craft is saved, so add them in the form's `_save_m2m()` (what `save_m2m()` calls) after the normal fields.

"At least one material" now means: one ticked **or** one typed. Make the `materials` field not required and check the two together in `clean()`.

## 4. Parts

An inline formset on `CraftPart`, like the photos. For each part's materials, a text field with the same comma-separated rule is simpler than a full checkbox list per row, and it can include materials that don't exist yet. Use the same two helpers as above. On edit, fill it in from the part's materials (`", ".join(...)`), and prefetch `materials` in the formset's queryset so that's not one query per part.

A part's materials are set in the part form's `_save_m2m()`: `self.instance.materials.set(...)`.

The model has a unique constraint on the part name per craft, in any case. A formset doesn't check one row against another for an expression constraint like that, so check it in the formset's `clean()`: collect the names with `casefold()` and raise "Each part name can only be used once."

## 5. Details (attributes)

`Craft.attributes` is a JSON dict, not a table, so a plain `formset_factory` with a `name` and `value` form, not a model formset:

- on edit, `initial=[{"name": k, "value": v} for k, v in craft.attributes.items()]`
- each row: both or neither. A name without a value (or the reverse) is an error on that row
- in the formset's `clean()`: the same name twice is an error
- `max_length` on the fields and `max_num` on the formset come from the model's constants, so the form and `Craft.clean()` agree
- after validation, build the dict from the rows that are filled in and not deleted, and set `craft.attributes` before `craft.save()`

## 6. Sources

An inline formset on `Source` (link and description). The model's check constraint already says "a link or a description". Give the constraint a `violation_error_message`, so the form shows that sentence. Without it, Django shows "Constraint "source_has_url_or_description" is violated", and with the model's own `clean()` checking the same rule you'd get both messages. With the message on the constraint, `clean()` isn't needed anymore.

That's a model change, so it needs a migration (`makemigrations`). It only changes the message, not the database.

## 7. Suggesting a category (FR-23)

A text field "Or suggest a new category" next to the category list. Make the list not required and decide in `clean()`:

- both filled in: error, pick one
- neither: error
- a suggestion: look for the name with `name__iexact`
  - not found: remember it, and create the category when saving, with `status="pending"` and `suggested_by` the user
  - approved: just use that category (someone typed a name that already exists)
  - pending: reuse it, so two people suggesting "Gourd carving" don't make two
  - rejected: error, it was already turned down

Create the category in the form's `save()`, not in `clean()`: if anything else on the page fails, nothing should be created. The form needs the user for `suggested_by`, so pass `user=request.user` to the form.

The rest is already in place: the filters count pending categories as "Other" (#23), and the category list only offers approved ones plus the craft's own on edit (#25). #29 is where an admin approves it.

## 8. "Add another" rows

A formset knows how many rows there are from the management form's `TOTAL_FORMS`. To add a row in the browser:

1. render `formset.empty_form` inside a `<template>`. Its field names contain `__prefix__` instead of a number
2. on click, copy the template's HTML with `__prefix__` replaced by the current `TOTAL_FORMS`, add it, and increase `TOTAL_FORMS` by one
3. hide the button when `MAX_NUM_FORMS` is reached
4. move the focus to the new row's first field, so keyboard and screen reader users know something happened

Without JavaScript the form must still work: there's always one empty row, and the button starts `hidden` and is only shown by the script.

## 9. Errors

The error summary now loops over a list of `(label, formset)` pairs from the view, so it can say "Part 2, Materials: ..." or "Details: Each detail name can only be used once". Formsets have three kinds of errors: field errors, a row's own errors (`non_field_errors`, e.g. the source rule) and errors about the whole list (`non_form_errors`, e.g. duplicate names). List all three.

## 10. Tests

Each formset post needs its management fields; a small helper that returns them for a prefix keeps the tests short, and the existing #25 tests need them for the new prefixes too (otherwise every post fails with "ManagementForm data is missing").

Worth testing: colours saved, labelled, checked on edit; typed materials reused in any case and not duplicated, mixed with ticked ones, at least one, too long; parts saved with materials, empty row skipped, part without materials, duplicate names, filled in and removed on edit; details saved as JSON, missing value or name, duplicate names, too long, filled in and removed on edit; sources saved, empty row skipped, a bad link, an emptied source on edit, removed on edit; category suggestion pending with the suggester, found under Other, not offered to others, kept on edit, approved name used, pending reused, rejected refused, not both, one needed, nothing created when the form fails; the "add another" markup.

# Part 2: snippets while building

## 11. Swatches in the template

```html
{% for choice in form.colors %}
    <div class="form-check form-check-inline">
        {{ choice.tag }}
        <label class="form-check-label" for="{{ choice.id_for_label }}">
            <span class="swatch swatch-small" style="background: {{ choice.data.value.instance.hex }}" aria-hidden="true"></span>
            {{ choice.choice_label }}
        </label>
    </div>
{% endfor %}
```

## 12. Material names

```python
def parse_material_names(text):
    names = []
    seen = set()
    for name in text.split(","):
        name = " ".join(name.split())
        if name and name.casefold() not in seen:
            seen.add(name.casefold())
            names.append(name)
    return names


def get_or_create_materials(names):
    materials = []
    for name in names:
        material = Material.objects.filter(name__iexact=name).first()
        if material is None:
            material = Material.objects.create(name=name)
        materials.append(material)
    return materials
```

```python
    def _save_m2m(self):
        super()._save_m2m()
        self.instance.materials.add(*get_or_create_materials(self.cleaned_data["new_materials"]))
```

## 13. The category decision

```python
    def clean_category_choice(self, cleaned_data):
        category = cleaned_data.get("category")
        new_name = " ".join(cleaned_data.get("new_category", "").split())
        if category and new_name:
            self.add_error("new_category", "Choose a category from the list or suggest a new one, not both.")
        elif new_name:
            existing = Category.objects.filter(name__iexact=new_name).first()
            if existing is None:
                self.new_category_name = new_name
            elif existing.status == Category.Status.REJECTED:
                self.add_error("new_category", "This category was suggested before and not accepted.")
            else:
                cleaned_data["category"] = existing
        elif not category:
            self.add_error("category", "Choose a category or suggest a new one.")

    def save(self, commit=True):
        if self.new_category_name:
            self.instance.category = Category.objects.create(
                name=self.new_category_name, status=Category.Status.PENDING, suggested_by=self.user,
            )
        return super().save(commit)
```

## 14. Details as a plain formset

```python
class BaseAttributeFormSet(BaseFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        seen = set()
        for name, _ in self.rows():
            if name.casefold() in seen:
                raise forms.ValidationError(f'Each detail name can only be used once ("{name}").')
            seen.add(name.casefold())

    def rows(self):
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE") or not data.get("name"):
                continue
            yield data["name"], data["value"]

    def as_dict(self):
        return dict(self.rows())
```

## 15. The constraint message

```python
models.CheckConstraint(
    condition=~Q(url="") | ~Q(description=""),
    name="source_has_url_or_description",
    violation_error_message="Add a link, a description, or both.",
),
```

## 16. "Add another"

```js
document.querySelectorAll(".add-row").forEach((button) => {
    const prefix = button.dataset.prefix;
    const total = document.getElementById(`id_${prefix}-TOTAL_FORMS`);
    const max = parseInt(document.getElementById(`id_${prefix}-MAX_NUM_FORMS`).value, 10);
    const rows = document.getElementById(`${prefix}-rows`);
    const template = document.getElementById(`${prefix}-empty`);
    const update = () => {
        button.hidden = parseInt(total.value, 10) >= max;
    };
    update();
    button.addEventListener("click", () => {
        const index = parseInt(total.value, 10);
        rows.insertAdjacentHTML("beforeend", template.innerHTML.replaceAll("__prefix__", index));
        total.value = index + 1;
        update();
        rows.lastElementChild.querySelector("input:not([type=hidden])").focus();
    });
});
```

## 17. Management fields in tests

```python
def management(prefix, total=0, initial=0):
    return {
        f"{prefix}-TOTAL_FORMS": str(total),
        f"{prefix}-INITIAL_FORMS": str(initial),
        f"{prefix}-MIN_NUM_FORMS": "0",
        f"{prefix}-MAX_NUM_FORMS": "1000",
    }
```
