from django.db import transaction
from django.db.models import Q

from .models import Craft, CraftPart, Material, Technique, Tool
from .search import rebuild_many

FIELDS = {Material: "materials", Technique: "techniques", Tool: "tools"}


def regroup(ids, target):
    if target.parent_id in ids:
        target.parent = None
        target.save(update_fields=["parent"])
    group = target.parent or target
    kinds = Material.objects.filter(parent__in=ids).exclude(pk=target.pk)
    pks = list(
        Craft.objects.filter(Q(materials__in=kinds) | Q(parts__materials__in=kinds)).values_list("pk", flat=True)
    )
    kinds.update(parent=group)
    return pks


@transaction.atomic
def merge(selected, target):
    model = type(target)
    field = FIELDS[model]
    ids = [pk for pk in selected.values_list("pk", flat=True) if pk != target.pk]
    crafts = list(Craft.objects.filter(**{f"{field}__in": ids}).distinct())
    parts = list(CraftPart.objects.filter(materials__in=ids).distinct()) if model is Material else []
    for craft in crafts:
        getattr(craft, field).add(target)
    for part in parts:
        part.materials.add(target)
    regrouped = regroup(ids, target) if model is Material else []
    model.objects.filter(pk__in=ids).delete()
    rebuild_many([craft.pk for craft in crafts] + [part.craft_id for part in parts] + regrouped)
    return len(ids), len(crafts), len(parts)
