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
