# AI output 23: sample data fixes after the demo (#41)

The AI assistant's explanations and code snippets for #41, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 23.

# Part 1: what the issue needs

## 1. What the demo feedback found, and what else is like it

Details (attributes) should say something about the object itself: a pattern, the number of strings, the width of a strip. "Loom: backstrap" on the huipil says how it was made, and that already has its own fields (technique and tools). Going through every craft:

| Craft | Detail | Problem | Fix |
| --- | --- | --- | --- |
| Huipil | Loom: backstrap | already in technique and tools | Brocade: two-faced, the same on both sides |
| Kente cloth | Loom: horizontal treadle loom | the tools already say it | remove it, keep Strip width |
| Bizen ware | Firing: wood kiln, several days | the process | Surface: ash and fire marks from the kiln |
| Anatolian kilim | Weave: slit tapestry | a copy of the technique | Motifs: stepped diamonds in rows, inside a patterned border |

Two more problems of the same kind:

- **"Sheep wool" and "Wool"** are separate materials, so the Wool filter misses the Chinchero textile. Use "Wool" (the alpaca wool stays separate).
- **Tool names** are free text, and the same tool appears under several names: saw and saws, kiln and "underground kiln" and "climbing or tunnel kiln", "pounce patterns" and "pricked paper patterns" (the same thing). Make them singular, one name per tool. This also prepares tools becoming a shared list later.

## 2. Getting corrections onto the live site

The loader only adds crafts that are missing, so a fixed `crafts.json` never reaches a database that already has the sample crafts. Add `--update`:

- only crafts by sample contributors (the same rule as `--remove`: in the file, `sample-` prefix, no usable password), found by name and author, so real users' crafts are never touched
- update what this issue changes: details, technique, tools, size, materials (parts' too, matched by name) and photo captions; add nothing
- a material that the update replaced and that nothing uses any more is deleted ("Sheep wool"); one that a real craft still uses stays
- count only crafts that actually changed, so running it twice says "Nothing to update"

Run it in `build.sh` and the Docker entrypoint after the normal load. Then every deploy brings the sample crafts in line with the file. The trade-off: admin edits to those fields of sample crafts are reset on the next deploy, which is fine because sample crafts are managed by the file.

## 3. Tests

- `--update`: the changed fields, part materials and captions; an unused old material removed; a replaced material that a real craft uses kept; real users' crafts untouched; a second run changes nothing; no crafts added
- checks on the real `crafts.json`, so the mistake can't come back: no detail repeats the technique or tools or is called "Loom", "Firing" or "Weave"; tool names have no plural or case duplicates; no "Sheep wool"

# Part 2: snippets

## Updating one craft

```python
def update_craft(craft, item, old_materials):
    changed = False
    for field, value in [
        ("technique", item.get("technique", "")),
        ("tools", item.get("tools", "")),
        ("size", item.get("size", "")),
        ("attributes", item.get("attributes", {})),
    ]:
        if getattr(craft, field) != value:
            setattr(craft, field, value)
            changed = True
    ...
    for target, names in targets:
        wanted = set(get_or_create_materials(names))
        current = set(target.materials.all())
        if wanted != current:
            old_materials.update(material.pk for material in current - wanted)
            target.materials.set(wanted)
            changed = True
```

## Removing materials nobody uses any more

```python
unused = Material.objects.filter(pk__in=old_materials, crafts__isnull=True, craft_parts__isnull=True)
counts["materials"] = unused.delete()[1].get("craft1.Material", 0)
```
