# AI output 26: measurements with units (#44)

The AI assistant's explanations and code snippets for #44, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 26.

# Part 1: what the issue needs

## 1. A table of measurements, not columns on the craft

Which dimensions apply differs per craft: a plate has a diameter, a rug a length and a width, a knife a length and a weight. Fixed `width` / `height` / `length` columns would mostly be empty and would still miss diameter. So a `Measurement` row per measurement:

- `kind`: length, width, height, depth, diameter, weight; each kind at most once per craft (a unique constraint)
- `value`: the number in one base unit, millimetres or grams, as a decimal with three places
- `unit`: the unit the contributor typed (mm, cm, m, in; g, kg), so the page shows it the way it was entered
- `approximate`: shown as "about"

Storing one base unit means measurements can be compared and later filtered ("smaller than 30 cm") whatever unit was typed. Decimals, not floats, so 25.4 mm per inch stays exact.

## 2. Rules, in the form and in the database

- the value is above zero
- a weight is in g or kg, every other kind in mm, cm, m or in
- each kind once per craft

The form gives readable errors; the same rules are check and unique constraints in the database, so scripts and the shell can't break them either. When the form already has an error on the unit, Django skips the constraints on that field, so the error isn't shown twice.

## 3. The form

A formset like parts and details, with "Add another": a kind, a number, a unit and an "Approximate" box. The unit list has two groups, Length and Weight; a few lines of script disable the units that don't fit the chosen kind (the server checks it anyway). The formset checks for the same kind twice before Django's own unique check (which would only say "Please correct the duplicate data for kind"), so the message can name the kind. The form converts the number to the base unit before the model is validated, and on edit shows it back in the typed unit. An empty row is skipped, as in the other formsets.

The old free-text size stays as "Size notes" for what a number can't say ("measured with the doors open").

## 4. Display

On the craft page, under "Measurements", one line each in the order of the kinds: "Length: about 180 cm", "Weight: 1.2 kg". Numbers are shown without trailing zeros.

## 5. Everything else that touches a craft

- The admin's craft page gets a measurements inline using the same form.
- The search text includes the measurements, and saving or deleting one rebuilds it.
- The sample data gets `measurements` per craft: the five sample crafts with a size get them, and the size text is cleared where the numbers say it all. The loader checks them, adds them, and `--update` replaces them when they differ.

## 6. Tests

Unit conversion both ways; saving in the base unit and showing the typed unit, in order; an empty row; the same kind twice; a unit that doesn't fit; zero and negative; editing shows the typed value, changing and removing; deleting the craft; the database constraints; searching; the sample loader and `--update`; bad sample measurements.

# Part 2: snippets

## Conversion

```python
FACTORS = {"mm": Decimal("1"), "cm": Decimal("10"), "m": Decimal("1000"), "in": Decimal("25.4"), "g": Decimal("1"), "kg": Decimal("1000")}


def to_base(amount, unit):
    return (Decimal(str(amount)) * FACTORS[unit]).quantize(BASE_STEP, rounding=ROUND_HALF_UP)


def from_base(value, unit):
    return (Decimal(value) / FACTORS[unit]).quantize(SHOWN_STEP, rounding=ROUND_HALF_UP)
```

## The database rule for units

```python
models.CheckConstraint(
    condition=(Q(kind="weight") & Q(unit__in=WEIGHT_UNITS))
    | (~Q(kind="weight") & Q(unit__in=LENGTH_UNITS)),
    name="measurement_unit_fits_kind",
)
```

## Converting before validation

```python
def _post_clean(self):
    amount = self.cleaned_data.get("amount")
    unit = self.cleaned_data.get("unit")
    if amount is not None and unit:
        self.instance.value = to_base(amount, unit)
    super()._post_clean()
```
