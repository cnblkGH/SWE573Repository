from django.db import migrations

STARTER_CATEGORIES = [
    "Textiles",
    "Ceramics",
    "Woodwork",
    "Metalwork",
    "Jewelry",
    "Basketry",
    "Leather",
    "Other",
]


def add_starter_categories(apps, schema_editor):
    Category = apps.get_model("craft1", "Category")
    for name in STARTER_CATEGORIES:
        Category.objects.get_or_create(name=name, defaults={"status": "approved"})


def remove_starter_categories(apps, schema_editor):
    Category = apps.get_model("craft1", "Category")
    Category.objects.filter(name__in=STARTER_CATEGORIES, suggested_by=None).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("craft1", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_starter_categories, remove_starter_categories),
    ]
