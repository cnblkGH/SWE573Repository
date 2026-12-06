import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0016_comment"),
        ("moderation", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="report",
            name="craft_comment",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="reports",
                to="craft1.comment",
                verbose_name="comment on a craft",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="report",
            name="report_has_exactly_one_target",
        ),
        migrations.AddConstraint(
            model_name="report",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(craft__isnull=False, story__isnull=True, craft_comment__isnull=True)
                    | models.Q(craft__isnull=True, story__isnull=False, craft_comment__isnull=True)
                    | models.Q(craft__isnull=True, story__isnull=True, craft_comment__isnull=False)
                ),
                name="report_has_exactly_one_target",
            ),
        ),
        migrations.AddConstraint(
            model_name="report",
            constraint=models.UniqueConstraint(
                condition=models.Q(status="open", craft_comment__isnull=False),
                fields=("reporter", "craft_comment"),
                name="one_open_report_per_user_per_comment",
                violation_error_message="You already reported this comment.",
            ),
        ),
    ]
