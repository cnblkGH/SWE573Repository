from django.db import transaction
from django.utils import timezone

from craft1.models import Craft

from .models import Report


def reports_on(target):
    if isinstance(target, Craft):
        return Report.objects.filter(craft=target)
    return Report.objects.filter(story=target)


def close_open_reports(target, status):
    return reports_on(target).filter(status=Report.Status.OPEN).update(
        status=status, resolved_at=timezone.now()
    )


@transaction.atomic
def hide(target, reason):
    target.is_hidden = True
    target.hidden_reason = reason
    target.save(update_fields=["is_hidden", "hidden_reason"])
    close_open_reports(target, Report.Status.RESOLVED)


def unhide(target):
    target.is_hidden = False
    target.hidden_reason = ""
    target.save(update_fields=["is_hidden", "hidden_reason"])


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
    return f"Story: {target}"


def targets_of(reports):
    targets = {}
    for report in reports.select_related("craft", "story__craft", "story__author"):
        target = report.target
        targets[(type(target), target.pk)] = target
    return list(targets.values())
