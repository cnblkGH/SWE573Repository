from django.db import migrations


COLORS = [
    ("Red", "#d32f2f"),
    ("Orange", "#f57c00"),
    ("Yellow", "#fbc02d"),
    ("Green", "#388e3c"),
    ("Blue", "#1976d2"),
    ("Purple", "#7b1fa2"),
    ("Pink", "#e91e63"),
    ("Brown", "#795548"),
    ("Black", "#000000"),
    ("White", "#ffffff"),
    ("Grey", "#9e9e9e"),
    ("Gold", "#d4af37"),
    ("Silver", "#c0c0c0"),
    ("Multicolour", "#8e44ad"),
]


def add_colors(apps, schema_editor):
    Color = apps.get_model("craft1", "Color")
    for order, (name, hex_value) in enumerate(COLORS, start=1):
       
        Color.objects.get_or_create(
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
