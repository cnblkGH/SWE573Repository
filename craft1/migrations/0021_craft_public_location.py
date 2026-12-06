from decimal import ROUND_HALF_UP, Decimal

from django.db import migrations, models

STEP = Decimal("0.1")


def fill_public_location(apps, schema_editor):
    Craft = apps.get_model("craft1", "Craft")
    for craft in Craft.objects.only("pk", "latitude", "longitude", "location_precision"):
        latitude, longitude = craft.latitude, craft.longitude
        if craft.location_precision == "region":
            latitude = latitude.quantize(STEP, rounding=ROUND_HALF_UP)
            longitude = longitude.quantize(STEP, rounding=ROUND_HALF_UP)
        Craft.objects.filter(pk=craft.pk).update(public_latitude=latitude, public_longitude=longitude)


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0020_collection"),
    ]

    operations = [
        migrations.AddField(
            model_name="craft",
            name="public_latitude",
            field=models.DecimalField(decimal_places=6, editable=False, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name="craft",
            name="public_longitude",
            field=models.DecimalField(decimal_places=6, editable=False, max_digits=9, null=True),
        ),
        migrations.AddIndex(
            model_name="craft",
            index=models.Index(fields=["public_latitude", "public_longitude"], name="craft_public_location_idx"),
        ),
        migrations.RunPython(fill_public_location, migrations.RunPython.noop),
    ]
