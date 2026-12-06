import django.core.validators
import django.db.models.deletion
import django.db.models.functions.text
from django.db import migrations, models

HELP = "One or two sentences for visitors who don't know the word."


def description():
    return models.TextField(
        blank=True,
        help_text=HELP,
        max_length=500,
        validators=[django.core.validators.MaxLengthValidator(500)],
    )


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0010_year_made_precision"),
    ]

    operations = [
        migrations.CreateModel(
            name="Technique",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("description", description()),
                ("name", models.CharField(max_length=100)),
            ],
            options={
                "ordering": ["name"],
                "abstract": False,
                "constraints": [
                    models.UniqueConstraint(
                        django.db.models.functions.text.Lower("name"),
                        name="unique_technique_name_ci",
                        violation_error_message="This technique already exists.",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="Tool",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("description", description()),
                ("name", models.CharField(max_length=100)),
            ],
            options={
                "ordering": ["name"],
                "abstract": False,
                "constraints": [
                    models.UniqueConstraint(
                        django.db.models.functions.text.Lower("name"),
                        name="unique_tool_name_ci",
                        violation_error_message="This tool already exists.",
                    )
                ],
            },
        ),
        migrations.AddField(
            model_name="material",
            name="description",
            field=description(),
        ),
        migrations.AddField(
            model_name="material",
            name="parent",
            field=models.ForeignKey(
                blank=True,
                help_text="The broader material, e.g. \"Wood\" for \"Birch wood\". Only one level: the broader material can't be a kind of another.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="kinds",
                to="craft1.material",
                verbose_name="kind of",
            ),
        ),
        migrations.AddConstraint(
            model_name="material",
            constraint=models.CheckConstraint(
                condition=models.Q(("parent", models.F("pk")), _negated=True),
                name="material_not_kind_of_itself",
                violation_error_message="A material can't be a kind of itself.",
            ),
        ),
        migrations.RenameField(
            model_name="craft",
            old_name="technique",
            new_name="technique_text",
        ),
        migrations.RenameField(
            model_name="craft",
            old_name="tools",
            new_name="tools_text",
        ),
        migrations.AddField(
            model_name="craft",
            name="techniques",
            field=models.ManyToManyField(blank=True, related_name="crafts", to="craft1.technique"),
        ),
        migrations.AddField(
            model_name="craft",
            name="tools",
            field=models.ManyToManyField(blank=True, related_name="crafts", to="craft1.tool"),
        ),
    ]
