from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0013_remove_craft_technique_text_tools_text"),
    ]

    operations = [
        UnaccentExtension(),
    ]
