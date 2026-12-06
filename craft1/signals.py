from django.conf import settings
from django.db.models import Q
from django.db.models.signals import m2m_changed, post_delete, post_save

from .models import Category, Craft, CraftPart, Material, Measurement, Technique, Tool
from .search import rebuild, rebuild_many

CHANGES = {"post_add", "post_remove", "post_clear"}


def craft_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        rebuild(instance.pk)


def part_changed(sender, instance, raw=False, **kwargs):
    if not raw:
        rebuild(instance.craft_id)


def craft_terms_changed(sender, instance, action, reverse, pk_set, **kwargs):
    if action not in CHANGES:
        return
    if reverse:
        rebuild_many(pk_set or [])
    else:
        rebuild(instance.pk)


def part_materials_changed(sender, instance, action, reverse, pk_set, **kwargs):
    if action not in CHANGES:
        return
    if reverse:
        rebuild_many(CraftPart.objects.filter(pk__in=pk_set or []).values_list("craft_id", flat=True))
    else:
        rebuild(instance.craft_id)


def material_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        rebuild_many(
            Craft.objects.filter(
                Q(materials=instance)
                | Q(parts__materials=instance)
                | Q(materials__parent=instance)
                | Q(parts__materials__parent=instance)
            ).values_list("pk", flat=True)
        )


def term_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        rebuild_many(instance.crafts.values_list("pk", flat=True))


def category_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        rebuild_many(instance.crafts.values_list("pk", flat=True))


def user_saved(sender, instance, raw=False, created=False, update_fields=None, **kwargs):
    if raw or created or (update_fields and set(update_fields) <= {"last_login", "password"}):
        return
    rebuild_many(Craft.objects.filter(author=instance).values_list("pk", flat=True))


def connect():
    post_save.connect(craft_saved, sender=Craft, dispatch_uid="search_craft_saved")
    post_save.connect(part_changed, sender=CraftPart, dispatch_uid="search_part_saved")
    post_delete.connect(part_changed, sender=CraftPart, dispatch_uid="search_part_deleted")
    post_save.connect(part_changed, sender=Measurement, dispatch_uid="search_measurement_saved")
    post_delete.connect(part_changed, sender=Measurement, dispatch_uid="search_measurement_deleted")
    m2m_changed.connect(craft_terms_changed, sender=Craft.materials.through, dispatch_uid="search_craft_materials")
    m2m_changed.connect(craft_terms_changed, sender=Craft.techniques.through, dispatch_uid="search_craft_techniques")
    m2m_changed.connect(craft_terms_changed, sender=Craft.tools.through, dispatch_uid="search_craft_tools")
    m2m_changed.connect(part_materials_changed, sender=CraftPart.materials.through, dispatch_uid="search_part_materials")
    post_save.connect(material_saved, sender=Material, dispatch_uid="search_material_saved")
    post_save.connect(term_saved, sender=Technique, dispatch_uid="search_technique_saved")
    post_save.connect(term_saved, sender=Tool, dispatch_uid="search_tool_saved")
    post_save.connect(category_saved, sender=Category, dispatch_uid="search_category_saved")
    post_save.connect(user_saved, sender=settings.AUTH_USER_MODEL, dispatch_uid="search_user_saved")
