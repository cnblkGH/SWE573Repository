# AI output 02: parts, attributes and with_material() for #17

Raw reply from the AI assistant, saved unchanged except for adding code fences and headings. The adapted version is in `craft1/`; the differences are explained in [AI_Development_Log.md](../AI_Development_Log.md), entry 2.

These are only the changed parts, as you asked.

## craft1/models.py: add to CraftQuerySet

```python
    def with_material(self, material):
        """Crafts that use the material, either directly or in one of their parts."""
        return self.filter(
            Q(materials=material) | Q(parts__materials=material)
        ).distinct()

```
## craft1/models.py: add to Craft (field and clean())

```python
    # Extra details as name/value pairs, e.g. {"Length": "2 m", "Weave": "plain"}.
    attributes = models.JSONField(default=dict, blank=True)

    MAX_ATTRIBUTES = 20
    MAX_ATTRIBUTE_NAME_LENGTH = 50
    MAX_ATTRIBUTE_VALUE_LENGTH = 200

    def clean(self):
        super().clean()
        attributes = self.attributes
        if not isinstance(attributes, dict):
            raise ValidationError(
                {"attributes": "Attributes must be name/value pairs, e.g. {\"Length\": \"2 m\"}."}
            )
        if len(attributes) > self.MAX_ATTRIBUTES:
            raise ValidationError(
                {"attributes": f"Use at most {self.MAX_ATTRIBUTES} attributes."}
            )
        errors = []
        for name, value in attributes.items():
            if not isinstance(value, str):
                errors.append(f'"{name}": the value must be text, not a number, list or object.')
                continue
            if not name.strip():
                errors.append("Every attribute needs a name.")
            elif len(name) > self.MAX_ATTRIBUTE_NAME_LENGTH:
                errors.append(
                    f'"{name[:20]}...": names can be at most {self.MAX_ATTRIBUTE_NAME_LENGTH} characters.'
                )
            if not value.strip():
                errors.append(f'"{name}": the value can\'t be empty.')
            elif len(value) > self.MAX_ATTRIBUTE_VALUE_LENGTH:
                errors.append(
                    f'"{name}": values can be at most {self.MAX_ATTRIBUTE_VALUE_LENGTH} characters.'
                )
        if errors:
            raise ValidationError({"attributes": errors})

```
## craft1/models.py: new model (put it after Craft)

```python
class CraftPart(models.Model):
    """
    A part of a craft made of its own materials, e.g. a metal blade and a
    wooden handle. List parts only when their materials differ from the
    craft's own.
    """

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="parts")
    name = models.CharField(max_length=80)
    materials = models.ManyToManyField(Material, related_name="craft_parts")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.name} ({self.craft})"

```
## craft1/admin.py: import, inline, and the CraftAdmin changes

```python
from .models import Category, Craft, CraftPart, Material, Photo, Source


class CraftPartInline(admin.TabularInline):
    model = CraftPart
    extra = 1
    fields = ["name", "materials", "order"]
    autocomplete_fields = ["materials"]
```
```python
    # in CraftAdmin
    inlines = [CraftPartInline, PhotoInline, SourceInline]
```
```python
        # in CraftAdmin.fieldsets, replace the "Details" entry
        ("Details", {"fields": ["size", "year_made", "attributes"]}),
```

## Notes

- Keys in a dict decoded from JSON are always strings, so clean() only checks the type of the values.
- blank=True on attributes is needed. Without it, Django's forms treat an empty {} as missing and reject it.
- clean() runs in forms and the admin, and through full_clean(), but not on a plain craft.save(). Seed scripts and tests that skip forms should call full_clean().
- If Craft already has a clean(), merge this into it rather than adding a second one. Python would silently keep only the last definition.
- with_material() needs .distinct(). A craft that has the material both directly and in a part, or in two parts, would otherwise appear more than once. It takes a Material object or an ID.
- CraftPart.materials is required, so a part needs at least one material in the admin. It uses related_name="craft_parts" so it doesn't clash with Craft.materials, which uses "crafts".
- autocomplete_fields in the inline relies on MaterialAdmin having search_fields. Yours does.
- In the admin, attributes is a raw JSON text box. For the public craft form, you'll probably want name and value input fields instead.
- Neither change is in DataModel.md yet. Add CraftPart and attributes there, and to the ER diagram, so your documentation stays in sync with the code. I haven't tested this code here.