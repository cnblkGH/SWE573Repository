# AI output 16: sample data (#31)

The AI assistant's explanations and code snippets for #31, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 16.

# Part 1: what the issue needs

## 1. A command, not a fixture

Django can load fixtures (`loaddata` with a JSON dump), but they don't fit here:

- fixtures store primary keys, so they clash with whatever is already in the database
- they can't resize photos or save them through the storage (`MEDIA_STORAGE=database` on the server)
- they can't skip what's already there, or remove exactly what they added

A management command (`craft1/management/commands/load_sample_data.py`) can do all of that. Keep the command itself thin and put the logic in a normal module (`craft1/sample.py`), so it's easy to test.

## 2. The data file

One JSON file in the repo, `craft1/sample_data/crafts.json`: a list of contributors and a list of crafts. Each craft is written the way a person would think about it, with names instead of ids: `"category": "Textiles"`, `"materials": ["Wool"]`, `"colors": ["Red"]`, its parts, sources, photos, stories and reports. The command turns names into objects, and reuses materials the same way the craft form does (`get_or_create_materials()`, any case).

A craft either has a `category` (an approved one) or a `suggest_category`, which becomes a pending category suggested by its author, so the "Other" and review features from #26 and #29 show up in the demo.

## 3. Check everything first

Validate the whole file before writing anything, and collect **all** problems instead of stopping at the first one: a missing field, an unknown country code or category or colour, a contributor that isn't listed, a coordinate out of range, a missing photo file, a photo without alt text or credit. Then the command stops with the full list, and the person fixing the file sees everything at once.

What the model already checks (the attributes' rules, field lengths) is left to `craft.full_clean()`, so the rules live in one place.

Everything is then written inside one transaction. If anything still fails, the database is back to how it was. Files saved to the disk are not part of the transaction, so the command remembers the photo files it saved and deletes them again if it fails.

## 4. Running it twice

A craft is identified by its name and its sample author. If it already exists, the command skips it completely: it doesn't add photos twice or overwrite anything. Contributors use `get_or_create`. So running the command again is safe and prints "Nothing to add".

## 5. Sample contributors

Usernames start with `sample-` and have **no usable password** (`set_unusable_password()`): nobody can log in as them, not even with an empty password. That's also what `--remove` relies on: it only touches users that are listed in the file, start with `sample-` *and* have no usable password. Someone who registers as `sample-ana` on the real site has a password, so their account is safe.

## 6. Removing

`--remove` deletes, in this order:

1. the sample contributors' crafts (photos cascade, and the `post_delete` signal deletes their files; stories and reports about those crafts cascade too)
2. the contributors (their own stories and reports cascade)
3. the categories they suggested, if no craft uses them anymore

Delete the crafts **before** the users. `Craft.author` is `SET_NULL`, so deleting the users first would keep their crafts as "deleted user".

Materials are left alone: they're shared, and an unused material does no harm.

## 7. Photos and credits

Photos are part of the repo, in `craft1/sample_data/photos/`. They must be your own or freely licensed (Wikimedia Commons is the easiest place: every file page shows the author and the license, often CC BY, CC BY-SA or CC0). Never use a photo just because it shows up in a search.

For each photo the file gives the alt text and a credit (author, license, source link). The command:

- resizes it with the same `resize_photo()` the craft form uses, so it's at most 1600 px and JPEG
- saves it through the normal storage, so it works with both `MEDIA_STORAGE` settings
- puts the credit into the photo's caption, which the craft page already shows ("Photo: author, license, source"). CC licenses require the credit to be visible where the photo is used
- `--write-credits` builds `CREDITS.md` from the same data, so the credits are written down once

`--without-photos` loads the crafts without any photos, to try everything before the photos are collected.

## 8. The content

Write the texts yourself, short and factual, and don't copy from articles. For each craft: what it is, how it's made, the culture it comes from, a real place (approximate city coordinates; a few as region only), and sources where you can (a Wikipedia article is fine as a starting point). Between them, the crafts should show every feature at least once: region only, a maker, parts, details, colours including multicolour, several photos, sources, stories, an open report, a pending category.

The stories and the report are invented examples; say so in the README.

## 9. Tests

Don't test with the real content and photos: write a small JSON file in a temporary folder in each test, and make tiny photos with Pillow.

- everything is created: crafts with colours, attributes, sources, parts, a region-only location, stories, a report, a pending category with its suggester
- photos resized, with alt text and the credit as caption
- sample contributors can't log in
- running twice adds nothing
- `--without-photos`
- with the database storage, the photos end up in `StoredFile`
- broken data (missing photo, several problems at once, unknown category or colour, a username without the prefix, invalid JSON, attributes the model refuses) stops with the messages, and nothing is left behind, not even photo files
- `--remove` removes only the sample data and keeps a real user's craft, a real user called `sample-…`, and a suggested category a real craft uses; removing twice
- `CREDITS.md` has a row per photo; a missing credit field is refused
- the real `crafts.json` passes the checks (apart from the photo files), has at least 15 crafts and at least 10 countries

# Part 2: snippets while building

## 10. The command

```python
class Command(BaseCommand):
    help = "Load the sample crafts from craft1/sample_data/crafts.json, or remove them with --remove."

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(sample.DEFAULT_FILE))
        parser.add_argument("--remove", action="store_true")
        parser.add_argument("--without-photos", action="store_true")
        parser.add_argument("--write-credits", action="store_true")

    def handle(self, *args, **options):
        path = Path(options["file"])
        try:
            data = sample.read(path)
            if options["remove"]:
                message = sample.summary(sample.remove(data), "Removed")
            else:
                counts = sample.load(data, path.parent / "photos", with_photos=not options["without_photos"])
                message = sample.summary(counts, "Added")
        except sample.SampleDataError as error:
            lines = "\n".join(f"- {problem}" for problem in error.problems)
            raise CommandError(f"The sample data has problems, nothing was changed:\n{lines}")
        self.stdout.write(self.style.SUCCESS(message))
```

## 11. Load in a transaction, clean up files on failure

```python
def load(data, photo_dir, with_photos=True):
    problems = validate(data, photo_dir, with_photos)
    if problems:
        raise SampleDataError(problems)
    saved_files = []
    try:
        with transaction.atomic():
            return add_all(data, photo_dir, with_photos, saved_files)
    except Exception:
        for name in saved_files:
            default_storage.delete(name)
        raise
```

## 12. A photo from a file on disk

```python
with (photo_dir / photo["file"]).open("rb") as handle:
    image = resize_photo(File(handle, name=photo["file"]))
Photo.objects.create(craft=craft, image=image, alt_text=photo["alt"], caption=caption(photo["credit"]), order=order)
```

## 13. Only real sample users

```python
def sample_users(data):
    names = [contributor.get("username", "") for contributor in data["contributors"]]
    users = User.objects.filter(username__in=names, username__startswith=USERNAME_PREFIX)
    return [user for user in users if not user.has_usable_password()]
```

## 14. Writing a file on Windows

`Path.write_text(text, encoding="utf-8", newline="\r\n")` with `"\n".join(lines)`. Joining with `"\r\n"` *and* letting Python translate line endings on Windows gives `\r\r\n`. And don't produce `CREDITS.md` with `> CREDITS.md` in PowerShell: that writes UTF-16.

## 15. Correction: "Ensure that there are no more than 6 decimal places"

`json.loads()` turns `37.87` into a Python **float**, and a float can't hold most decimal fractions exactly: `Decimal(37.87)` is `37.86999999999999744204615126363933086395263671875`. Passed straight into the `DecimalField`, `full_clean()` sees far more than 6 decimal places and refuses every craft.

Convert through the text form instead, which gives exactly what's written in the file, and round to the field's 6 places:

```python
COORDINATE_STEP = Decimal("0.000001")


def coordinate(value):
    return Decimal(str(value)).quantize(COORDINATE_STEP)
```

(Another way is `json.loads(text, parse_float=Decimal)`, which reads every number in the file as a `Decimal`; converting only the two coordinates keeps the rest of the data simple.)

