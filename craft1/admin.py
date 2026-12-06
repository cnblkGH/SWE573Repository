from django.contrib import admin, messages
from django.db.models import Case, Count, Q, Value, When
from django.urls import reverse
from django.utils.html import format_html

from moderation.admin_actions import confirm_page, hide_targets, unhide_targets
from moderation.models import Report

from . import categories, terms
from .forms import MeasurementForm, MergeMaterialsForm, MoveCraftsForm, merge_form
from .models import (
    Category,
    Color,
    Craft,
    CraftPart,
    CraftStory,
    Activity,
    Appreciation,
    Collection,
    CollectionItem,
    Comment,
    CraftFollow,
    Follow,
    Material,
    Measurement,
    Photo,
    Source,
    Technique,
    Tool,
)


class ReportInline(admin.TabularInline):
    model = Report
    extra = 0
    can_delete = False
    show_change_link = True
    fields = ["reason", "comment", "status", "reporter", "created_at", "resolved_at"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class CraftReportInline(ReportInline):
    fk_name = "craft"


class StoryReportInline(ReportInline):
    fk_name = "story"


class CommentReportInline(ReportInline):
    fk_name = "craft_comment"


class CraftPartInline(admin.TabularInline):
    model = CraftPart
    extra = 1
    fields = ["name", "materials", "order"]
    autocomplete_fields = ["materials"]


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 1
    fields = ["image", "alt_text", "caption", "order"]


class MeasurementInline(admin.TabularInline):
    model = Measurement
    form = MeasurementForm
    extra = 1
    fields = ["kind", "amount", "unit", "approximate"]


class SourceInline(admin.TabularInline):
    model = Source
    extra = 1
    fields = ["url", "description"]


@admin.register(Craft)
class CraftAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "country", "author", "is_hidden", "created_at"]
    list_filter = ["is_hidden", "category", "colors", "country", "location_precision"]
    search_fields = ["name", "culture", "maker_name", "techniques__name"]
    filter_horizontal = ["materials", "colors"]
    autocomplete_fields = ["techniques", "tools"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [CraftPartInline, MeasurementInline, PhotoInline, SourceInline, CraftReportInline]
    actions = ["hide_crafts", "unhide_crafts"]
    fieldsets = [
        (None, {"fields": ["name", "category", "description", "author"]}),
        (
            "How it is made",
            {"fields": ["maker_name", "how_made", "techniques", "tools", "materials"]},
        ),
        ("Culture", {"fields": ["culture"]}),
        (
            "Location",
            {
                "fields": [
                    "country",
                    ("latitude", "longitude"),
                    "location_precision",
                    "region_name",
                ]
            },
        ),
        ("Details", {"fields": ["size", "year_precision", "year_from", "year_to", "colors", "attributes"]}),
        ("Moderation", {"fields": ["is_hidden", "hidden_reason"]}),
        ("Dates", {"fields": ["created_at", "updated_at"]}),
    ]

    def save_model(self, request, obj, form, change):
        # A craft added in the admin belongs to the admin who added it,
        # unless an author was picked.
        if not change and obj.author is None:
            obj.author = request.user
        super().save_model(request, obj, form, change)

    @admin.action(description="Hide the selected crafts", permissions=["change"])
    def hide_crafts(self, request, queryset):
        return hide_targets(self, request, queryset, list(queryset), "hide_crafts")

    @admin.action(description="Show the selected crafts again", permissions=["change"])
    def unhide_crafts(self, request, queryset):
        unhide_targets(self, request, list(queryset))


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "status", "suggested_by", "craft_count", "created_at"]
    list_filter = ["status"]
    search_fields = ["name"]
    readonly_fields = ["created_at"]
    list_select_related = ["suggested_by"]
    actions = ["approve_suggestions", "merge_suggestions", "reject_suggestions"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(craft_total=Count("crafts"))

    def get_ordering(self, request):
        pending_first = Case(When(status=Category.Status.PENDING, then=Value(0)), default=Value(1))
        return [pending_first.asc(), "name"]

    @admin.display(description="Crafts", ordering="craft_total")
    def craft_count(self, obj):
        url = reverse("admin:craft1_craft_changelist")
        return format_html('<a href="{}?category__id__exact={}">{}</a>', url, obj.pk, obj.craft_total)

    def report_skipped(self, request, queryset, chosen):
        skipped = queryset.count() - chosen.count()
        if skipped:
            self.message_user(
                request,
                f"{skipped} skipped: only pending suggestions can be changed, and never \"{categories.OTHER}\".",
                messages.WARNING,
            )

    @admin.action(description="Approve the selected suggestions", permissions=["change"])
    def approve_suggestions(self, request, queryset):
        chosen = categories.reviewable(queryset)
        self.report_skipped(request, queryset, chosen)
        count = categories.approve(queryset)
        if count:
            self.message_user(request, f"{count} approved.", messages.SUCCESS)

    def move_crafts(self, request, queryset, action, title, intro, button, apply_change):
        chosen = categories.reviewable(queryset)
        if not chosen.exists():
            self.report_skipped(request, queryset, chosen)
            return None
        if "apply" in request.POST:
            form = MoveCraftsForm(request.POST)
            if form.is_valid():
                self.report_skipped(request, queryset, chosen)
                count, moved = apply_change(queryset, form.cleaned_data["category"])
                self.message_user(
                    request,
                    f"{count} suggestion(s) done, {moved} craft(s) moved to {form.cleaned_data['category']}.",
                    messages.SUCCESS,
                )
                return None
        else:
            form = MoveCraftsForm()
        labels = [f"{category} ({category.craft_total} crafts)" for category in chosen]
        return confirm_page(
            self,
            request,
            queryset,
            action=action,
            title=title,
            intro=intro,
            targets=list(chosen),
            labels=labels,
            button=button,
            form=form,
        )

    @admin.action(description="Merge the selected suggestions into another category", permissions=["change"])
    def merge_suggestions(self, request, queryset):
        return self.move_crafts(
            request,
            queryset,
            "merge_suggestions",
            "Merge",
            "Their crafts move to the category you choose, then these suggestions are deleted.",
            "Merge",
            categories.merge,
        )

    @admin.action(description="Reject the selected suggestions", permissions=["change"])
    def reject_suggestions(self, request, queryset):
        return self.move_crafts(
            request,
            queryset,
            "reject_suggestions",
            "Reject",
            "Their crafts move to the category you choose. These suggestions are kept as rejected, so they can't be suggested again.",
            "Reject",
            categories.reject,
        )


class GroupFilter(admin.SimpleListFilter):
    title = "group"
    parameter_name = "group"

    def lookups(self, request, model_admin):
        return [
            ("none", "No group yet"),
            ("groups", "Broader materials"),
            ("kinds", "Kinds of another material"),
        ]

    def queryset(self, request, queryset):
        if self.value() == "none":
            return queryset.filter(parent__isnull=True, kinds__isnull=True)
        if self.value() == "groups":
            return queryset.filter(kinds__isnull=False).distinct()
        if self.value() == "kinds":
            return queryset.filter(parent__isnull=False)
        return queryset


def merge_page(model_admin, request, queryset, action, form_class, field, message, intro):
    if "apply" in request.POST:
        form = form_class(request.POST)
        if form.is_valid():
            target = form.cleaned_data[field]
            count, crafts, parts = terms.merge(queryset, target)
            if count:
                model_admin.message_user(request, message(count, target, crafts, parts), messages.SUCCESS)
            else:
                model_admin.message_user(
                    request,
                    f"Nothing to merge: only {target} was selected.",
                    messages.WARNING,
                )
            return None
    else:
        form = form_class()
    return confirm_page(
        model_admin,
        request,
        queryset,
        action=action,
        title="Merge",
        intro=intro,
        targets=list(queryset),
        labels=[model_admin.merge_label(entry) for entry in queryset],
        button="Merge",
        form=form,
    )


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ["name", "parent", "has_description", "craft_count", "part_count"]
    list_filter = [GroupFilter]
    list_select_related = ["parent"]
    search_fields = ["name"]
    fields = ["name", "parent", "description"]
    actions = ["merge_materials"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            craft_total=Count("crafts", distinct=True),
            part_total=Count("craft_parts", distinct=True),
        )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "parent":
            choices = Q(parent__isnull=True)
            object_id = request.resolver_match.kwargs.get("object_id") if request.resolver_match else None
            if object_id:
                choices &= ~Q(pk=object_id)
            kwargs["queryset"] = Material.objects.filter(choices)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    @admin.display(description="Description", boolean=True)
    def has_description(self, obj):
        return bool(obj.description)

    @admin.display(description="Crafts", ordering="craft_total")
    def craft_count(self, obj):
        return obj.craft_total

    @admin.display(description="Parts", ordering="part_total")
    def part_count(self, obj):
        return obj.part_total

    def merge_label(self, material):
        return f"{material}: used by {material.craft_total} craft(s) and {material.part_total} part(s)"

    @admin.action(description="Merge the selected materials into one", permissions=["change"])
    def merge_materials(self, request, queryset):
        return merge_page(
            self,
            request,
            queryset,
            "merge_materials",
            MergeMaterialsForm,
            "material",
            lambda count, target, crafts, parts: (
                f"{count} material(s) merged into {target}: {crafts} craft(s) and {parts} part(s) updated."
            ),
            "The crafts and parts that use these materials get the material you keep instead, then the others are deleted. "
            "Their kinds become kinds of the material you keep. The material you keep can be one of these or another one.",
        )


class TermAdmin(admin.ModelAdmin):
    list_display = ["name", "has_description", "craft_count"]
    search_fields = ["name"]
    fields = ["name", "description"]
    actions = ["merge_entries"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(craft_total=Count("crafts", distinct=True))

    @admin.display(description="Description", boolean=True)
    def has_description(self, obj):
        return bool(obj.description)

    @admin.display(description="Crafts", ordering="craft_total")
    def craft_count(self, obj):
        return obj.craft_total

    def merge_label(self, entry):
        return f"{entry}: used by {entry.craft_total} craft(s)"

    @admin.action(description="Merge the selected %(verbose_name_plural)s into one", permissions=["change"])
    def merge_entries(self, request, queryset):
        name = self.model._meta.verbose_name
        plural = self.model._meta.verbose_name_plural
        return merge_page(
            self,
            request,
            queryset,
            "merge_entries",
            merge_form(self.model),
            "entry",
            lambda count, target, crafts, parts: f"{count} {name}(s) merged into {target}: {crafts} craft(s) updated.",
            f"The crafts that use these {plural} get the {name} you keep instead, then the others are deleted. "
            f"The {name} you keep can be one of these or another one.",
        )


@admin.register(Technique)
class TechniqueAdmin(TermAdmin):
    pass


@admin.register(Tool)
class ToolAdmin(TermAdmin):
    pass


@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ["name", "swatch", "hex", "order"]
    list_editable = ["order"]
    search_fields = ["name"]

    @admin.display(description="Colour")
    def swatch(self, obj):
        return format_html(
            '<span style="display:inline-block;width:1.5em;height:1.5em;'
            'border:1px solid #999;background:{}"></span>',
            obj.hex,
        )


@admin.register(CraftStory)
class CraftStoryAdmin(admin.ModelAdmin):
    list_display = ["craft", "author", "is_hidden", "created_at"]
    list_filter = ["is_hidden"]
    search_fields = ["text", "author__username", "craft__name"]
    autocomplete_fields = ["craft", "author"]
    readonly_fields = ["created_at", "updated_at"]
    fields = ["craft", "author", "text", "is_hidden", "hidden_reason", "created_at", "updated_at"]
    inlines = [StoryReportInline]
    actions = ["hide_stories", "unhide_stories"]

    @admin.action(description="Hide the selected stories", permissions=["change"])
    def hide_stories(self, request, queryset):
        return hide_targets(self, request, queryset, list(queryset), "hide_stories")

    @admin.action(description="Show the selected stories again", permissions=["change"])
    def unhide_stories(self, request, queryset):
        unhide_targets(self, request, list(queryset))


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ["follower", "followed", "created_at"]
    search_fields = ["follower__username", "followed__username"]
    list_select_related = ["follower", "followed"]
    autocomplete_fields = ["follower", "followed"]
    readonly_fields = ["created_at"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["short_text", "craft", "author", "is_hidden", "created_at"]
    list_filter = ["is_hidden"]
    search_fields = ["text", "author__username", "craft__name"]
    list_select_related = ["craft", "author"]
    autocomplete_fields = ["craft", "author"]
    readonly_fields = ["created_at"]
    fields = ["craft", "author", "text", "is_hidden", "hidden_reason", "created_at"]
    inlines = [CommentReportInline]
    actions = ["hide_comments", "unhide_comments"]

    @admin.display(description="Comment")
    def short_text(self, obj):
        if len(obj.text) > 60:
            return f"{obj.text[:60]}..."
        return obj.text

    @admin.action(description="Hide the selected comments", permissions=["change"])
    def hide_comments(self, request, queryset):
        return hide_targets(self, request, queryset, list(queryset), "hide_comments")

    @admin.action(description="Show the selected comments again", permissions=["change"])
    def unhide_comments(self, request, queryset):
        unhide_targets(self, request, list(queryset))


@admin.register(CraftFollow)
class CraftFollowAdmin(admin.ModelAdmin):
    list_display = ["user", "craft", "created_at"]
    search_fields = ["user__username", "craft__name"]
    list_select_related = ["user", "craft"]
    autocomplete_fields = ["user", "craft"]
    readonly_fields = ["created_at"]


@admin.register(Appreciation)
class AppreciationAdmin(admin.ModelAdmin):
    list_display = ["user", "craft", "created_at"]
    search_fields = ["user__username", "craft__name"]
    list_select_related = ["user", "craft"]
    autocomplete_fields = ["user", "craft"]
    readonly_fields = ["created_at"]


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ["text", "user", "kind", "read", "created_at"]
    list_filter = ["kind", "read"]
    search_fields = ["text", "user__username"]
    list_select_related = ["user"]
    readonly_fields = ["user", "kind", "text", "reason", "link", "created_at", "read"]

    def has_add_permission(self, request):
        return False


class CollectionItemInline(admin.TabularInline):
    model = CollectionItem
    extra = 0
    autocomplete_fields = ["craft"]
    readonly_fields = ["added_at"]


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "public", "created_at"]
    list_filter = ["public"]
    search_fields = ["name", "owner__username"]
    list_select_related = ["owner"]
    autocomplete_fields = ["owner"]
    readonly_fields = ["created_at"]
    inlines = [CollectionItemInline]
