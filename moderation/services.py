from django.db import transaction
from django.utils import timezone

from craft1 import activity
from craft1.models import Comment, Craft, CraftStory

from .models import Report


def reports_on(target):
    if isinstance(target, Craft):
        return Report.objects.filter(craft=target)
    if isinstance(target, CraftStory):
        return Report.objects.filter(story=target)
    return Report.objects.filter(craft_comment=target)


def close_open_reports(target, status):
    return reports_on(target).filter(status=Report.Status.OPEN).update(
        status=status, resolved_at=timezone.now()
    )


@transaction.atomic
def hide(target, reason, actor=None):
    target.is_hidden = True
    target.hidden_reason = reason
    target.save(update_fields=["is_hidden", "hidden_reason"])
    activity.hidden(target, reason, actor)
    close_open_reports(target, Report.Status.RESOLVED)


def unhide(target, actor=None):
    was_hidden = target.is_hidden
    target.is_hidden = False
    target.hidden_reason = ""
    target.save(update_fields=["is_hidden", "hidden_reason"])
    if was_hidden:
        activity.shown(target, actor)


@transaction.atomic
def dismiss(target):
    close_open_reports(target, Report.Status.DISMISSED)


@transaction.atomic
def delete(target):
    close_open_reports(target, Report.Status.RESOLVED)
    target.delete()


def label(target):
    if isinstance(target, Craft):
        return f"Craft: {target}"
    if isinstance(target, Comment):
        return f"Comment: {target}"
    return f"Story: {target}"


def site_url(target):
    if isinstance(target, Craft):
        return target.get_absolute_url()
    if isinstance(target, Comment):
        return f"{target.craft.get_absolute_url()}#comment-{target.pk}"
    return f"{target.craft.get_absolute_url()}#story-{target.pk}"


def admin_url_name(target):
    if isinstance(target, Craft):
        return "admin:craft1_craft_change"
    if isinstance(target, Comment):
        return "admin:craft1_comment_change"
    return "admin:craft1_craftstory_change"


def targets_of(reports):
    targets = {}
    for report in reports.select_related(
        "craft", "story__craft", "story__author", "craft_comment__craft", "craft_comment__author"
    ):
        target = report.target
        targets[(type(target), target.pk)] = target
    return list(targets.values())
