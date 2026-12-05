from django.db import transaction

from .models import Craft, CraftPart, Material
from .search import rebuild_many


@transaction.atomic
def merge(selected, target):
    ids = [pk for pk in selected.values_list("pk", flat=True) if pk != target.pk]
    crafts = list(Craft.objects.filter(materials__in=ids).distinct())
    parts = list(CraftPart.objects.filter(materials__in=ids).distinct())
    for craft in crafts:
        craft.materials.add(target)
    for part in parts:
        part.materials.add(target)
    Material.objects.filter(pk__in=ids).delete()
    rebuild_many([craft.pk for craft in crafts] + [part.craft_id for part in parts])
    return len(ids), len(crafts), len(parts)
