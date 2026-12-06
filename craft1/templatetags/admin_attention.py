from django import template
from django.urls import reverse

from accounts.models import ModeratorMessage
from moderation.models import Report

from .. import categories
from ..models import Category

register = template.Library()


@register.simple_tag(takes_context=True)
def needs_attention(context):
    user = context["request"].user
    items = []
    if user.has_perm("moderation.view_report"):
        count = Report.objects.filter(status=Report.Status.OPEN).count()
        if count:
            items.append({
                "count": count,
                "label": "open report" if count == 1 else "open reports",
                "url": f'{reverse("admin:moderation_report_changelist")}?status__exact={Report.Status.OPEN}',
            })
    if user.has_perm("craft1.view_category"):
        count = categories.reviewable(Category.objects.all()).count()
        if count:
            items.append({
                "count": count,
                "label": "category suggestion to review" if count == 1 else "category suggestions to review",
                "url": f'{reverse("admin:craft1_category_changelist")}?status__exact={Category.Status.PENDING}',
            })
    if user.has_perm("accounts.view_moderatormessage"):
        count = ModeratorMessage.objects.filter(handled=False).count()
        if count:
            items.append({
                "count": count,
                "label": "message from a banned account" if count == 1 else "messages from banned accounts",
                "url": f'{reverse("admin:accounts_moderatormessage_changelist")}?handled__exact=0',
            })
    return items
