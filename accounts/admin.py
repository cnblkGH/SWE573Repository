from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.db.models import BooleanField, Value
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils.html import format_html

from moderation.admin_actions import confirm_page

from . import bans
from .forms import BanForm
from .models import ModeratorMessage, Profile


class BannedFilter(admin.SimpleListFilter):
    title = "suspended"
    parameter_name = "banned"
    field = "profile__banned"

    def lookups(self, request, model_admin):
        return [("yes", "Suspended"), ("no", "Not suspended")]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(**{self.field: True})
        if self.value() == "no":
            return queryset.exclude(**{self.field: True})
        return queryset


class SenderBannedFilter(BannedFilter):
    title = "still suspended"
    field = "user__profile__banned"


class ProfileInline(admin.StackedInline):
    model = Profile
    fk_name = "user"
    can_delete = False
    extra = 0
    max_num = 1
    fields = ["banned", "ban_reason", "banned_at", "banned_by"]
    readonly_fields = fields
    verbose_name = "suspension"
    verbose_name_plural = "suspension"

    def has_add_permission(self, request, obj=None):
        return False


admin.site.unregister(User)


@admin.register(User)
class AccountAdmin(UserAdmin):
    list_display = [*UserAdmin.list_display, "is_banned"]
    list_filter = [*UserAdmin.list_filter, BannedFilter]
    list_select_related = ["profile"]
    inlines = [ProfileInline]
    actions = ["ban_users", "lift_bans"]

    @admin.display(description="Suspended", boolean=True, ordering=Coalesce("profile__banned", Value(False), output_field=BooleanField()))
    def is_banned(self, obj):
        try:
            return obj.profile.banned
        except Profile.DoesNotExist:
            return False

    @admin.action(description="Ban the selected users", permissions=["change"])
    def ban_users(self, request, queryset):
        chosen = [user for user in queryset if bans.can_ban(user, request.user)]
        skipped = queryset.count() - len(chosen)
        if not chosen:
            self.message_user(request, "Staff users and your own account can't be banned.", messages.WARNING)
            return None
        if "apply" in request.POST:
            form = BanForm(request.POST)
            if form.is_valid():
                for user in chosen:
                    bans.ban(user, form.cleaned_data["reason"], request.user)
                if skipped:
                    self.message_user(
                        request, f"{skipped} skipped: staff users and your own account can't be banned.", messages.WARNING
                    )
                self.message_user(
                    request, f"{len(chosen)} banned and logged out. Their crafts and stories stay.", messages.SUCCESS
                )
                return None
        else:
            form = BanForm()
        return confirm_page(
            self,
            request,
            queryset,
            action="ban_users",
            title="Ban",
            intro="These users are logged out and can't log in again until the ban is lifted. At login they see the reason and can write to the moderators. Their crafts and stories stay.",
            targets=chosen,
            labels=[user.username for user in chosen],
            button="Ban",
            form=form,
        )

    @admin.action(description="Lift the ban", permissions=["change"])
    def lift_bans(self, request, queryset):
        lifted = sum(bans.lift(user) for user in queryset)
        self.message_user(request, f"Ban lifted for {lifted} user(s).", messages.SUCCESS)


@admin.register(ModeratorMessage)
class ModeratorMessageAdmin(admin.ModelAdmin):
    list_display = ["user_link", "short_text", "still_suspended", "handled", "created_at"]
    list_filter = ["handled", SenderBannedFilter]
    search_fields = ["text", "user__username"]
    list_select_related = ["user__profile"]
    readonly_fields = ["user_link", "ban_reason", "text", "created_at"]
    fields = ["user_link", "ban_reason", "text", "created_at", "handled"]
    actions = ["lift_bans", "mark_handled"]

    @admin.display(description="User", ordering="user__username")
    def user_link(self, obj):
        url = reverse("admin:auth_user_change", args=[obj.user_id])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)

    @admin.display(description="Still suspended", boolean=True, ordering=Coalesce("user__profile__banned", Value(False), output_field=BooleanField()))
    def still_suspended(self, obj):
        try:
            return obj.user.profile.banned
        except Profile.DoesNotExist:
            return False

    @admin.display(description="Reason for the ban")
    def ban_reason(self, obj):
        ban = bans.active_ban(obj.user)
        return ban.ban_reason if ban else "Not suspended"

    @admin.action(description="Lift the ban of the senders and mark as handled", permissions=["change"])
    def lift_bans(self, request, queryset):
        users = {message.user for message in queryset.select_related("user")}
        lifted = sum(bans.lift(user) for user in users)
        ModeratorMessage.objects.filter(user__in=users, handled=False).update(handled=True)
        self.message_user(
            request,
            f"Ban lifted for {lifted} user(s); their messages are marked as handled.",
            messages.SUCCESS,
        )

    def has_add_permission(self, request):
        return False

    @admin.display(description="Message")
    def short_text(self, obj):
        if len(obj.text) > 80:
            return f"{obj.text[:80]}..."
        return obj.text

    @admin.action(description="Mark as handled", permissions=["change"])
    def mark_handled(self, request, queryset):
        count = queryset.update(handled=True)
        self.message_user(request, f"{count} marked as handled.", messages.SUCCESS)
