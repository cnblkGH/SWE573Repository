# AI output 03: colours for #18

Raw reply from the AI assistant, saved unchanged except for adding code fences and headings. The adapted version is in `craft1/`; the differences are explained in [AI_Development_Log.md](../AI_Development_Log.md), entry 3.

These are only the changed parts. Your last migration is 0003_craft_attributes_craftpart, so the migration files below follow from that.

## craft1/models.py: new imports (merge into your existing ones)

```python
from django.core.validators import RegexValidator

```
## craft1/models.py: new model (put it before Craft, since Craft refers to it)

```python
class Color(models.Model):
    """A colour from the fixed list that crafts can be tagged with."""

    name = models.CharField(max_length=30, unique=True)
    hex = models.CharField(
        max_length=7,
        validators=[
            RegexValidator(
                r"^#[0-9a-f]{6}$",
                'Use a lowercase hex colour such as "#ff0000".',
            )
        ],
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(hex__regex=r"^#[0-9a-f]{6}$"),
                name="color_hex_format",
            ),
        ]

    def __str__(self):
        return self.name

```
## craft1/models.py: add to Craft

```python
    colors = models.ManyToManyField(Color, blank=True, related_name="crafts")

```
## craft1/migrations/0005_seed_colors.py: new file

```python
from django.db import migrations

COLORS = [
    ("red", "#d32f2f"),
    ("orange", "#f57c00"),
    ("yellow", "#fbc02d"),
    ("green", "#388e3c"),
    ("blue", "#1976d2"),
    ("purple", "#7b1fa2"),
    ("pink", "#e91e63"),
    ("brown", "#795548"),
    ("black", "#000000"),
    ("white", "#ffffff"),
    ("grey", "#9e9e9e"),
    ("gold", "#d4af37"),
    ("silver", "#c0c0c0"),
    ("multicolour", "#8e44ad"),
]


def add_colors(apps, schema_editor):
    Color = apps.get_model("craft1", "Color")
    for order, (name, hex_value) in enumerate(COLORS, start=1):
        Color.objects.update_or_create(
            name=name, defaults={"hex": hex_value, "order": order}
        )


def remove_colors(apps, schema_editor):
    Color = apps.get_model("craft1", "Color")
    Color.objects.filter(name__in=[name for name, _ in COLORS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("craft1", "0004_color_craft_colors"),
    ]

    operations = [
        migrations.RunPython(add_colors, remove_colors),
    ]

```
## craft1/admin.py: imports (merge into your existing ones)

```python
from django.utils.html import format_html

from .models import Category, Color, Craft, CraftPart, Material, Photo, Source

```
## craft1/admin.py: changes in CraftAdmin

```python
    filter_horizontal = ["materials", "colors"]
```
```python
        # in CraftAdmin.fieldsets, replace the "Details" entry
        ("Details", {"fields": ["size", "year_made", "colors", "attributes"]}),

```
## craft1/admin.py: new admin

```python
@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ["name", "swatch", "hex", "order"]
    list_editable = ["order"]
    search_fields = ["name"]

    @admin.display(description="Colour")
    def swatch(self, obj):
        return format_html(
            '<span style="display:inline-block;width:1.5em;height:1.5em;'
            'border:1px solid #999;background:{}"></span>',
            obj.hex,
        )
```

## Notes

- The order of steps matters. First add the model code and run python manage.py makemigrations craft1, which should generate 0004_color_craft_colors. Then add the seed file and run migrate. If Django names the schema migration differently, change the dependency in 0005_seed_colors.py to match.
- The seed migration uses apps.get_model(), not an import of Color. A data migration has to use the model as it was at that point in the migration history. Importing the current model would break the migration as soon as Color changes later.
- update_or_create by name means the migration can be run again safely. Going backwards deletes only these 14 colours.
- Multicolour has no real single hex value. I used a purple-ish #8e44ad as a placeholder. Anywhere you draw swatches, check the name and draw a rainbow gradient for multicolour.
- Hex values must be lowercase, which keeps them consistent. The validator gives a readable form error, and the check constraint stops bad values that skip forms.
- The model and fields are named Color, while the data uses British spelling (grey, multicolour), as you wrote them. You may want to settle on one spelling for the text shown to users.
- list_editable lets you reorder colours directly from the colour list in the admin.
- Add Color and Craft.colors to DataModel.md and the ER diagram. I haven't tested this code here.