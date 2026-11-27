from django.contrib import admin
from django.utils.html import format_html

from moderation.admin_actions import hide_targets, unhide_targets
from moderation.models import Report

from .models import Category, Color, Craft, CraftPart, CraftStory, Material, Photo, Source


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


class CraftPartInline(admin.TabularInline):
    model = CraftPart
    extra = 1
    fields = ["name", "materials", "order"]
    autocomplete_fields = ["materials"]


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 1
    fields = ["image", "alt_text", "caption", "order"]


class SourceInline(admin.TabularInline):
    model = Source
    extra = 1
    fields = ["url", "description"]


@admin.register(Craft)
class CraftAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "country", "author", "is_hidden", "created_at"]
    list_filter = ["is_hidden", "category", "colors", "country", "location_precision"]
    search_fields = ["name", "culture", "maker_name", "technique"]
    filter_horizontal = ["materials", "colors"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [CraftPartInline, PhotoInline, SourceInline, CraftReportInline]
    actions = ["hide_crafts", "unhide_crafts"]
    fieldsets = [
        (None, {"fields": ["name", "category", "description", "author"]}),
        (
            "How it is made",
            {"fields": ["maker_name", "how_made", "technique", "tools", "materials"]},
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
        ("Details", {"fields": ["size", "year_made", "colors", "attributes"]}),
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
    list_display = ["name", "status", "suggested_by", "created_at"]
    list_filter = ["status"]
    search_fields = ["name"]
    readonly_fields = ["created_at"]


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]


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
