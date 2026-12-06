import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0008_craft_search"),
    ]

    operations = [
        migrations.CreateModel(
            name="Measurement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("length", "Length"), ("width", "Width"), ("height", "Height"), ("depth", "Depth"), ("diameter", "Diameter"), ("weight", "Weight")], max_length=10)),
                ("value", models.DecimalField(decimal_places=3, max_digits=12)),
                ("unit", models.CharField(choices=[("mm", "mm"), ("cm", "cm"), ("m", "m"), ("in", "in"), ("g", "g"), ("kg", "kg")], max_length=2)),
                ("approximate", models.BooleanField(default=False)),
                ("craft", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="measurements", to="craft1.craft")),
            ],
            options={
                "ordering": ["id"],
                "constraints": [
                    models.UniqueConstraint(fields=("craft", "kind"), name="measurement_one_per_kind", violation_error_message="Each measurement can only be given once."),
                    models.CheckConstraint(condition=models.Q(("value__gt", 0)), name="measurement_value_positive"),
                    models.CheckConstraint(condition=models.Q(models.Q(("kind", "weight"), ("unit__in", ["g", "kg"])), models.Q(models.Q(("kind", "weight"), _negated=True), ("unit__in", ["mm", "cm", "m", "in"])), _connector="OR"), name="measurement_unit_fits_kind"),
                ],
            },
        ),
    ]
