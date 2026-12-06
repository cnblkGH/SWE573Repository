# AI output 27: year made with precision (#45)

The AI assistant's explanations and code snippets for #45, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 27.

# Part 1: what the issue needs

## 1. Two years and a precision

A single year forces a contributor to invent an exact year or leave it empty. Every case can be described with two years and a word for how exact they are:

| Precision | Years stored | Shown |
| --- | --- | --- |
| exact | from | 1989 |
| around | from | c. 1950 |
| between | from, to | 1920–1940 |
| century | from, to (1801, 1900) | 19th century |
| unknown | none | Date unknown |
| not given | none | nothing |

Storing a century as its first and last year, not as the number 19, keeps every precision comparable as years, so a filter by period later needs no special case.

## 2. One place for the rules

The rules go in `Craft.clean()`, so the craft form and the admin share them:

- the years the precision doesn't use are cleared (an "exact" craft can't keep a second year)
- exact and around need a year; between needs both, the second after the first; a century must be a whole century
- nothing in the future (for a century: not after the current one)

`clean()` already checked the details; both sets of errors are now collected and reported together. The database also refuses a second year before the first.

## 3. The form

- "Date made" (not "Year made", since a range or a century is more than a year) is a choice of precision, then "Year", "To year" and, only in the form, "Century" (a number: 19 for the 1800s). The form turns the century into its two years before the model is validated, and shows it back as a number on edit.
- A short script shows only the fields the chosen precision needs; without JavaScript all of them stay visible and the server ignores the ones that don't apply.
- When the century is missing or in the future, the error is shown under "Century" only, not a second time under the hidden "Year".

## 4. Existing data

A migration adds the three fields, copies every `year_made` into "exact" with that year, and removes `year_made`. The sample data uses `year_precision` and `year_from`; the loader checks them with the same rules and `--update` applies them.

## 5. Tests

The display for each precision and the ordinals (1st, 2nd, 3rd, 11th to 13th, 21st, 22nd); each precision saved and shown through the form; not given; the invalid cases with their messages; a century shown back as a number; the database rule; searching by "19th century"; the sample loader, `--update` and its checks.

# Part 2: snippets

## Centuries

```python
def century_years(century):
    return (century - 1) * CENTURY_YEARS + 1, century * CENTURY_YEARS


def century_of(year):
    return (year - 1) // CENTURY_YEARS + 1


def ordinal(number):
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"
```

## Copying the old year

```python
def copy_year_made(apps, schema_editor):
    Craft = apps.get_model("craft1", "Craft")
    Craft.objects.filter(year_made__isnull=False).update(year_precision="exact", year_from=models.F("year_made"))
```
