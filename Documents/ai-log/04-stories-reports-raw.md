# AI output 04: stories and reports for #19

Raw reply from the AI assistant, saved unchanged except for adding code fences and headings. The adapted version is in `craft1/` and `moderation/`; the differences are explained in [AI_Development_Log.md](../AI_Development_Log.md), entry 4.

These are the new and changed parts only. The moderation app is new, so its two files are complete.

## craft1/models.py: new queryset and model (put them after Craft)

```python
class CraftStoryQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Stories that are not hidden, plus the user's own hidden ones. Staff see all."""
        if user is not None and user.is_authenticated:
            if user.is_staff:
                return self.all()
            return self.filter(Q(is_hidden=False) | Q(author=user))
        return self.filter(is_hidden=False)


class CraftStory(models.Model):
    """A registered user's own story about a craft. One per user per craft."""

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="stories")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="craft_stories",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_hidden = models.BooleanField(default=False)
    hidden_reason = models.TextField(blank=True)

    objects = CraftStoryQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "craft stories"
        constraints = [
            models.UniqueConstraint(
                fields=["craft", "author"],
                name="one_story_per_user_per_craft",
            ),
        ]

    def __str__(self):
        return f"Story by {self.author} on {self.craft}"

```
## craft1/admin.py: import and new admin

```python
from .models import Category, Color, Craft, CraftPart, CraftStory, Material, Photo, Source
```
```python
@admin.register(CraftStory)
class CraftStoryAdmin(admin.ModelAdmin):
    list_display = ["craft", "author", "is_hidden", "created_at"]
    list_filter = ["is_hidden"]
    search_fields = ["text", "author__username", "craft__name"]
    autocomplete_fields = ["craft", "author"]
    readonly_fields = ["created_at", "updated_at"]
    fields = ["craft", "author", "text", "is_hidden", "hidden_reason", "created_at", "updated_at"]

```
## moderation/models.py: new file

```python
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Report(models.Model):
    """A user's report about a craft or a story. Exactly one of the two is set."""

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
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports_made",
    )
    reason = models.CharField(max_length=20, choices=Reason.choices)
    comment = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(craft__isnull=False, story__isnull=True)
                    | Q(craft__isnull=True, story__isnull=False)
                ),
                name="report_has_exactly_one_target",
            ),
            models.UniqueConstraint(
                fields=["reporter", "craft"],
                condition=Q(status="open", craft__isnull=False),
                name="one_open_report_per_user_per_craft",
            ),
            models.UniqueConstraint(
                fields=["reporter", "story"],
                condition=Q(status="open", story__isnull=False),
                name="one_open_report_per_user_per_story",
            ),
        ]

    def __str__(self):
        return f"{self.get_reason_display()} report on {self.target}"

    @property
    def target(self):
        """The reported craft or story, whichever is set."""
        return self.craft if self.craft_id is not None else self.story

    def clean(self):
        # Same rule as the check constraint, but as a form error.
        if (self.craft_id is None) == (self.story_id is None):
            raise ValidationError("A report is about either a craft or a story, not both or neither.")

```
## moderation/admin.py: new file

```python
from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["id", "target_display", "reason", "status", "reporter", "created_at"]
    list_filter = ["status", "reason"]
    search_fields = ["comment", "reporter__username", "craft__name", "story__text"]
    autocomplete_fields = ["craft", "story", "reporter"]
    readonly_fields = ["created_at"]
    fields = [
        "craft",
        "story",
        "reporter",
        "reason",
        "comment",
        "status",
        "created_at",
        "resolved_at",
    ]

    @admin.display(description="Reported")
    def target_display(self, obj):
        if obj.craft_id is not None:
            return f"Craft: {obj.craft}"
        return f"Story: {obj.story}"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "craft", "story__author", "story__craft", "reporter"
        )
```

## Notes

- Create the app with python manage.py startapp moderation, which also creates apps.py. Add "moderation" to INSTALLED_APPS, then run makemigrations craft1 moderation and migrate.
- Check your CraftQuerySet.visible_to(). The version I wrote earlier gave staff nothing extra. If you didn't add a staff rule since, the two querysets now behave differently. Pick one rule for both. You could move it into a shared base queryset that both inherit from.
- CraftStory.visible_to() only looks at the story. A visible story on a hidden craft still passes. Craft pages filter the craft first, so that's fine there, but a "latest stories" list would need .filter(craft__in=Craft.objects.visible_to(user)).
- The one-story rule applies to every story, including hidden ones, so a user whose story was hidden can't write a second one. Edit the constraint if you want different behaviour.
- PostgreSQL never treats two NULLs as equal, so the unique constraints would ignore rows with an empty target anyway. The craft__isnull=False and story__isnull=False conditions just make that explicit and keep the index small.
- reporter uses related_name="reports_made". Without it, user.reports would be confusingly close to craft.reports.
- resolved_at isn't set automatically when the status changes. Set it in the admin action or service that resolves reports.
- autocomplete_fields needs search_fields on the related admins. CraftAdmin and Django's UserAdmin have them, and CraftStoryAdmin above adds them.
- Update DataModel.md and the ER diagram with CraftStory and the new Report. The old Report in the data model had only a craft. I haven't tested this code here.