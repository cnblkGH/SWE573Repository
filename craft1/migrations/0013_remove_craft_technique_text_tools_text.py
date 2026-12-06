from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0012_fill_techniques_tools"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="craft",
            name="technique_text",
        ),
        migrations.RemoveField(
            model_name="craft",
            name="tools_text",
        ),
    ]
