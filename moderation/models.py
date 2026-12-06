from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Report(models.Model):
    """A user's report about a craft, a story or a comment. Exactly one of the three is set."""

    class Reason(models.TextChoices):
        WRONG_INFO = "wrong_info", "Wrong information"
        INAPPROPRIATE = "inappropriate", "Inappropriate content"
        COPYRIGHT = "copyright", "Copyright"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"

    craft = models.ForeignKey(
        "craft1.Craft",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
    )
    story = models.ForeignKey(
        "craft1.CraftStory",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
    )
    craft_comment = models.ForeignKey(
        "craft1.Comment",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
        verbose_name="comment on a craft",
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports_made",
    )
    reason = models.CharField(max_length=20, choices=Reason.choices)
    comment = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    # set by the moderation action that closes the report (UC-09), not automatically
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(craft__isnull=False, story__isnull=True, craft_comment__isnull=True)
                    | Q(craft__isnull=True, story__isnull=False, craft_comment__isnull=True)
                    | Q(craft__isnull=True, story__isnull=True, craft_comment__isnull=False)
                ),
                name="report_has_exactly_one_target",
            ),
            # only one *open* report per user per target; reporting again after it's closed is fine
            models.UniqueConstraint(
                fields=["reporter", "craft"],
                condition=Q(status="open", craft__isnull=False),
                name="one_open_report_per_user_per_craft",
                violation_error_message="You already reported this craft.",
            ),
            models.UniqueConstraint(
                fields=["reporter", "story"],
                condition=Q(status="open", story__isnull=False),
                name="one_open_report_per_user_per_story",
                violation_error_message="You already reported this story.",
            ),
            models.UniqueConstraint(
                fields=["reporter", "craft_comment"],
                condition=Q(status="open", craft_comment__isnull=False),
                name="one_open_report_per_user_per_comment",
                violation_error_message="You already reported this comment.",
            ),
        ]

    def __str__(self):
        return f"{self.get_reason_display()} report on {self.target}"

    @property
    def target(self):
        """The reported craft, story or comment, whichever is set."""
        if self.craft_id is not None:
            return self.craft
        if self.story_id is not None:
            return self.story
        return self.craft_comment

    def clean(self):
        # Same rule as the check constraint, but as a form error.
        targets = [self.craft_id, self.story_id, self.craft_comment_id]
        if sum(target is not None for target in targets) != 1:
            raise ValidationError("A report is about exactly one craft, story or comment.")
