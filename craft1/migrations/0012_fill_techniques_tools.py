from django.db import migrations


def split_names(text):
    names = []
    seen = set()
    for name in (text or "").split(","):
        name = " ".join(name.split())
        if name and name.casefold() not in seen:
            seen.add(name.casefold())
            names.append(name)
    return names


def entries(model, names):
    found = []
    for name in names:
        name = name[:100]
        entry = model.objects.filter(name__iexact=name).first()
        if entry is None:
            entry = model.objects.create(name=name)
        found.append(entry)
    return found


def to_lists(apps, schema_editor):
    Craft = apps.get_model("craft1", "Craft")
    Technique = apps.get_model("craft1", "Technique")
    Tool = apps.get_model("craft1", "Tool")
    for craft in Craft.objects.all():
        craft.techniques.set(entries(Technique, split_names(craft.technique_text)))
        craft.tools.set(entries(Tool, split_names(craft.tools_text)))


def to_text(apps, schema_editor):
    Craft = apps.get_model("craft1", "Craft")
    for craft in Craft.objects.prefetch_related("techniques", "tools"):
        craft.technique_text = ", ".join(entry.name for entry in craft.techniques.all())[:100]
        craft.tools_text = ", ".join(entry.name for entry in craft.tools.all())[:200]
        craft.save(update_fields=["technique_text", "tools_text"])


class Migration(migrations.Migration):

    dependencies = [
        ("craft1", "0011_techniques_tools_material_groups"),
    ]

    operations = [
        migrations.RunPython(to_lists, to_text),
    ]
