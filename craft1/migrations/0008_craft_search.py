from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.operations import TrigramExtension
from django.contrib.postgres.search import SearchVectorField
from django.db import migrations, models

from craft1.search import normalize


def fill_search_names(apps, schema_editor):
    Craft = apps.get_model("craft1", "Craft")
    for craft in Craft.objects.only("pk", "name"):
        Craft.objects.filter(pk=craft.pk).update(search_name=normalize(craft.name))


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0007_alter_source_source_has_url_or_description"),
    ]

    operations = [
        TrigramExtension(),
        migrations.AddField(
            model_name="craft",
            name="search_name",
            field=models.CharField(blank=True, default="", editable=False, max_length=200),
        ),
        migrations.AddField(
            model_name="craft",
            name="search_vector",
            field=SearchVectorField(editable=False, null=True),
        ),
        migrations.AddIndex(
            model_name="craft",
            index=GinIndex(fields=["search_vector"], name="craft_search_vector_idx"),
        ),
        migrations.RunPython(fill_search_names, migrations.RunPython.noop),
    ]
