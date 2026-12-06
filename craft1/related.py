from django.db.models import Case, Count, F, IntegerField, Q, Value, When

from .models import Craft

LIMIT = 6
TECHNIQUE_POINTS = 10
TOOL_POINTS = 3
MATERIAL_POINTS = 2
COUNTRY_POINTS = 1


def candidates(user):
    if user is not None and user.is_authenticated:
        return Craft.objects.filter(Q(is_hidden=False) | Q(author=user))
    return Craft.objects.filter(is_hidden=False)


def related_crafts(craft, user):
    techniques = [technique.pk for technique in craft.techniques.all()]
    tools = [tool.pk for tool in craft.tools.all()]
    materials = [material.pk for material in craft.materials.all()]
    if not (techniques or tools or materials):
        return []
    crafts = (
        candidates(user)
        .exclude(pk=craft.pk)
        .annotate(
            shared_techniques=Count("techniques", filter=Q(techniques__in=techniques), distinct=True),
            shared_tools=Count("tools", filter=Q(tools__in=tools), distinct=True),
            shared_materials=Count("materials", filter=Q(materials__in=materials), distinct=True),
        )
        .filter(Q(shared_techniques__gt=0) | Q(shared_tools__gt=0) | Q(shared_materials__gt=0))
        .annotate(
            score=F("shared_techniques") * TECHNIQUE_POINTS
            + F("shared_tools") * TOOL_POINTS
            + F("shared_materials") * MATERIAL_POINTS
            + Case(When(country=craft.country, then=Value(COUNTRY_POINTS)), default=Value(0), output_field=IntegerField())
        )
        .order_by("-score", "name", "pk")
        .select_related("category")
        .prefetch_related("photos", "techniques", "tools", "materials")[:LIMIT]
    )
    crafts = list(crafts)
    for other in crafts:
        other.shared = shared_labels(craft, other, set(techniques), set(tools), set(materials))
    return crafts


def names(items, ids):
    return [item.name for item in items if item.pk in ids]


def shared_labels(craft, other, techniques, tools, materials):
    labels = []
    same_techniques = names(other.techniques.all(), techniques)
    if same_techniques:
        word = "technique" if len(same_techniques) == 1 else "techniques"
        labels.append(f"Same {word}: {', '.join(same_techniques)}")
    same_tools = names(other.tools.all(), tools)
    if same_tools:
        labels.append(f"Tools: {', '.join(same_tools)}")
    same_materials = names(other.materials.all(), materials)
    if same_materials:
        labels.append(f"Materials: {', '.join(same_materials)}")
    if other.country == craft.country:
        labels.append(f"Also from {craft.country.name}")
    return labels
