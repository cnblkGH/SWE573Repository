from django.db import transaction

from .models import Category, Craft
from .search import rebuild_many

OTHER = "Other"


def reviewable(categories):
    return categories.filter(status=Category.Status.PENDING).exclude(name__iexact=OTHER)


def reviewable_ids(categories, exclude=None):
    ids = reviewable(categories).values_list("pk", flat=True)
    return [pk for pk in ids if pk != exclude]


def approve(suggestions):
    ids = reviewable_ids(suggestions)
    return Category.objects.filter(pk__in=ids).update(status=Category.Status.APPROVED)


def check_target(target):
    if target.status != Category.Status.APPROVED:
        raise ValueError("Crafts can only be moved to an approved category.")


def move_crafts(ids, target):
    crafts = Craft.objects.filter(category_id__in=ids)
    pks = list(crafts.values_list("pk", flat=True))
    moved = crafts.update(category=target)
    rebuild_many(pks)
    return moved


@transaction.atomic
def merge(suggestions, target):
    check_target(target)
    ids = reviewable_ids(suggestions, exclude=target.pk)
    moved = move_crafts(ids, target)
    Category.objects.filter(pk__in=ids).delete()
    return len(ids), moved


@transaction.atomic
def reject(suggestions, target):
    check_target(target)
    ids = reviewable_ids(suggestions, exclude=target.pk)
    moved = move_crafts(ids, target)
    Category.objects.filter(pk__in=ids).update(status=Category.Status.REJECTED)
    return len(ids), moved
