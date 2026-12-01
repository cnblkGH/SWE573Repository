from django.contrib import admin, messages
from django.db.models import Case, Count, IntegerField, OuterRef, Q, Subquery, Value, When
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils.html import format_html

from craft1.models import Craft

from . import services
from .admin_actions import confirm_page, hide_targets
from .models import Report


def open_reports_on_same_target():
    same = Report.objects.filter(status=Report.Status.OPEN).filter(
        Q(craft__isnull=False, craft=OuterRef("craft"))
        | Q(story__isnull=False, story=OuterRef("story"))
    )
    count = same.order_by().values("status").annotate(total=Count("pk")).values("total")[:1]
    return Coalesce(Subquery(count, output_field=IntegerField()), Value(0))


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = [
        "target_name",
        "open_on_target",
        "reason",
        "short_comment",
        "status",
        "reporter",
        "created_at",
    ]
    list_filter = ["status", "reason"]
    search_fields = ["comment", "reporter__username", "craft__name", "story__text"]
    fields = [
        "target_link",
        "view_on_site_link",
        "reporter",
        "reason",
        "comment",
        "status",
        "created_at",
        "resolved_at",
    ]
    readonly_fields = fields
    actions = ["hide_items", "delete_items", "dismiss_reports"]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("craft", "story__author", "story__craft", "reporter")
            .annotate(open_count=open_reports_on_same_target())
        )

    def get_ordering(self, request):
        open_first = Case(When(status=Report.Status.OPEN, then=Value(0)), default=Value(1))
        return [open_first.asc(), "craft_id", "story_id", "-created_at"]

    def has_add_permission(self, request):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    @admin.display(description="Reported")
    def target_name(self, obj):
        return services.label(obj.target)

    @admin.display(description="Reported")
    def target_link(self, obj):
        target = obj.target
        if isinstance(target, Craft):
            url = reverse("admin:craft1_craft_change", args=[target.pk])
        else:
            url = reverse("admin:craft1_craftstory_change", args=[target.pk])
        return format_html('<a href="{}">{}</a>', url, services.label(target))

    @admin.display(description="On the site")
    def view_on_site_link(self, obj):
        target = obj.target
        if isinstance(target, Craft):
            url = target.get_absolute_url()
        else:
            url = f"{target.craft.get_absolute_url()}#story-{target.pk}"
        return format_html('<a href="{}">{}</a>', url, url)

    @admin.display(description="Open reports on it", ordering="open_count")
    def open_on_target(self, obj):
        return obj.open_count

    @admin.display(description="Comment")
    def short_comment(self, obj):
        if len(obj.comment) > 60:
            return f"{obj.comment[:60]}..."
        return obj.comment

    @admin.action(description="Hide the reported items", permissions=["change"])
    def hide_items(self, request, queryset):
        return hide_targets(self, request, queryset, services.targets_of(queryset), "hide_items")

    @admin.action(description="Delete the reported items", permissions=["change"])
    def delete_items(self, request, queryset):
        targets = services.targets_of(queryset)
        if "apply" in request.POST:
            for target in targets:
                services.delete(target)
            self.message_user(request, f"{len(targets)} deleted.", messages.SUCCESS)
            return None
        return confirm_page(
            self,
            request,
            queryset,
            action="delete_items",
            title="Delete",
            intro="These will be deleted, with everything that belongs to them (photos, stories, reports). This can't be undone.",
            targets=targets,
            button="Delete",
        )

    @admin.action(description="Dismiss the reports (the items stay as they are)", permissions=["change"])
    def dismiss_reports(self, request, queryset):
        targets = services.targets_of(queryset)
        for target in targets:
            services.dismiss(target)
        self.message_user(
            request,
            f"Open reports on {len(targets)} item(s) dismissed.",
            messages.SUCCESS,
        )
