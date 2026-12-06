from django.db import migrations, models


def copy_year_made(apps, schema_editor):
    Craft = apps.get_model("craft1", "Craft")
    Craft.objects.filter(year_made__isnull=False).update(year_precision="exact", year_from=models.F("year_made"))


def copy_back(apps, schema_editor):
    Craft = apps.get_model("craft1", "Craft")
    Craft.objects.filter(year_precision__in=["exact", "around"]).update(year_made=models.F("year_from"))


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0009_measurement"),
    ]

    operations = [
        migrations.AddField(
            model_name="craft",
            name="year_precision",
            field=models.CharField(blank=True, choices=[("", "Not given"), ("exact", "Exact year"), ("around", "Around a year"), ("between", "Between two years"), ("century", "A century"), ("unknown", "Unknown")], default="", max_length=10),
        ),
        migrations.AddField(
            model_name="craft",
            name="year_from",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="craft",
            name="year_to",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.RunPython(copy_year_made, copy_back),
        migrations.RemoveField(
            model_name="craft",
            name="year_made",
        ),
        migrations.AddConstraint(
            model_name="craft",
            constraint=models.CheckConstraint(condition=models.Q(("year_from__isnull", True), ("year_to__isnull", True), ("year_to__gte", models.F("year_from")), _connector="OR"), name="craft_year_range"),
        ),
    ]
