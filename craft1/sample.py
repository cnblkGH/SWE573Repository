import json
from collections import Counter
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone
from django_countries import countries

from moderation.models import Report

from . import activity
from .forms import TERM_NAME_LENGTH, get_or_create_materials, get_or_create_terms, parse_names, resize_photo
from .models import (
    Activity,
    Appreciation,
    Category,
    Collection,
    CollectionItem,
    Color,
    Comment,
    Craft,
    CraftFollow,
    CraftPart,
    CraftStory,
    Follow,
    Material,
    Measurement,
    Photo,
    Source,
    Technique,
    Tool,
)
from .dates import normalize as normalize_years
from .dates import problems as year_problems
from .units import to_base, units_for

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_data"
DEFAULT_FILE = SAMPLE_DIR / "crafts.json"
USERNAME_PREFIX = "sample-"
NAME_FIELDS = ["first_name", "last_name"]
NAME_LENGTH = User._meta.get_field("first_name").max_length
NAMES = {
    "crafts": ("craft", "crafts"),
    "photos": ("photo", "photos"),
    "contributors": ("contributor", "contributors"),
    "stories": ("story", "stories"),
    "reports": ("report", "reports"),
    "suggested categories": ("suggested category", "suggested categories"),
    "descriptions": ("description", "descriptions"),
    "comments": ("comment", "comments"),
    "follows": ("follow", "follows"),
    "followed crafts": ("followed craft", "followed crafts"),
    "appreciations": ("appreciation", "appreciations"),
    "collections": ("collection", "collections"),
}
SOCIAL_KEYS = ["stories", "comments", "follows", "followed crafts", "appreciations", "collections"]
TERM_LISTS = [("techniques", "technique", Technique), ("tools", "tools", Tool)]
GLOSSARY_MODELS = {"techniques": Technique, "tools": Tool, "materials": Material}
REQUIRED_TEXT = ["name", "author", "description", "how_made", "culture", "country"]
CREDIT_FIELDS = ["author", "license", "source"]
COORDINATE_STEP = Decimal("0.000001")


class SampleDataError(Exception):
    def __init__(self, problems):
        self.problems = problems
        super().__init__("\n".join(problems))


def read(path):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SampleDataError([f"{path} doesn't exist."])
    except json.JSONDecodeError as error:
        raise SampleDataError([f"{path} isn't valid JSON: {error}"])
    if not isinstance(data, dict) or not isinstance(data.get("contributors"), list) or not isinstance(data.get("crafts"), list):
        raise SampleDataError([f'{path} needs a "contributors" list and a "crafts" list.'])
    return data


def caption(credit):
    return f"Photo: {credit['author']}, {credit['license']}, {credit['source']}"


def check_contributors(data, problems):
    names = []
    for contributor in data["contributors"]:
        username = contributor.get("username", "") if isinstance(contributor, dict) else ""
        if not username.startswith(USERNAME_PREFIX):
            problems.append(f'Contributor "{username}": usernames must start with "{USERNAME_PREFIX}".')
        for field in NAME_FIELDS:
            value = contributor.get(field, "") if isinstance(contributor, dict) else ""
            if not isinstance(value, str) or len(value) > NAME_LENGTH:
                problems.append(f'Contributor "{username}": "{field}" must be text of at most {NAME_LENGTH} characters.')
        names.append(username)
    if len(names) != len(set(names)):
        problems.append("Contributors: a username is listed twice.")
    return set(names)


def check_photos(label, item, photo_dir, problems):
    photos = item.get("photos", [])
    if not photos:
        problems.append(f"{label}: needs at least one photo.")
    for photo in photos:
        file_name = photo.get("file", "")
        if not (photo_dir / file_name).is_file():
            problems.append(f'{label}: photo "{file_name}" is missing from {photo_dir}.')
        if not photo.get("alt", "").strip():
            problems.append(f'{label}: photo "{file_name}" needs alt text.')
        credit = photo.get("credit", {})
        missing = [field for field in CREDIT_FIELDS if not str(credit.get(field, "")).strip()]
        if missing:
            problems.append(f'{label}: photo "{file_name}" needs a credit ({", ".join(missing)}).')
        elif len(caption(credit)) > Photo._meta.get_field("caption").max_length:
            problems.append(f'{label}: the credit of photo "{file_name}" is too long for a caption.')


def check_craft(label, item, contributors, photo_dir, with_photos, problems):
    for field in REQUIRED_TEXT:
        if not str(item.get(field, "")).strip():
            problems.append(f'{label}: "{field}" is missing.')
    if item.get("author") and item["author"] not in contributors:
        problems.append(f'{label}: author "{item["author"]}" isn\'t in the contributors.')
    if item.get("country") and not countries.name(item["country"]):
        problems.append(f'{label}: "{item["country"]}" isn\'t a country code.')
    for field, limit in [("latitude", 90), ("longitude", 180)]:
        value = item.get(field)
        if not isinstance(value, (int, float)) or not -limit <= value <= limit:
            problems.append(f'{label}: "{field}" must be a number between -{limit} and {limit}.')
    if item.get("precision", "exact") not in ("exact", "region"):
        problems.append(f'{label}: "precision" must be "exact" or "region".')
    if item.get("precision") == "region" and not item.get("region_name"):
        problems.append(f'{label}: "region" needs a "region_name".')
    if bool(item.get("category")) == bool(item.get("suggest_category")):
        problems.append(f'{label}: give either "category" or "suggest_category".')
    elif item.get("category") and not Category.objects.filter(
        name=item["category"], status=Category.Status.APPROVED
    ).exists():
        problems.append(f'{label}: category "{item["category"]}" doesn\'t exist or isn\'t approved.')
    if not item.get("materials"):
        problems.append(f"{label}: needs at least one material.")
    unknown_colors = set(item.get("colors", [])) - set(Color.objects.values_list("name", flat=True))
    if unknown_colors:
        problems.append(f'{label}: unknown colours: {", ".join(sorted(unknown_colors))}.')
    precision = item.get("year_precision", "")
    if precision not in Craft.YearPrecision.values:
        problems.append(f'{label}: "year_precision" "{precision}" is unknown.')
    else:
        years = [item.get("year_from"), item.get("year_to")]
        if any(year is not None and (not isinstance(year, int) or isinstance(year, bool) or year < 1) for year in years):
            problems.append(f'{label}: "year_from" and "year_to" must be whole years.')
        else:
            for message in year_problems(precision, *normalize_years(precision, *years), timezone.now().year).values():
                problems.append(f"{label}: {message}")
    kinds = []
    for measurement in item.get("measurements", []):
        kind = measurement.get("kind")
        value = measurement.get("value")
        if kind not in Measurement.Kind.values:
            problems.append(f'{label}: measurement kind "{kind}" is unknown.')
        elif measurement.get("unit") not in units_for(kind):
            problems.append(f'{label}: "{measurement.get("unit")}" isn\'t a unit for {kind}.')
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            problems.append(f"{label}: every measurement needs a value above zero.")
        kinds.append(kind)
    if len(kinds) != len(set(kinds)):
        problems.append(f"{label}: a measurement kind is listed twice.")
    for part in item.get("parts", []):
        if not part.get("name") or not part.get("materials"):
            problems.append(f"{label}: every part needs a name and materials.")
    for source in item.get("sources", []):
        if not source.get("url") and not source.get("description"):
            problems.append(f"{label}: every source needs a url or a description.")
    check_date(label, item, problems)
    story_authors = [story.get("author") for story in item.get("stories", [])]
    if len(story_authors) != len(set(story_authors)):
        problems.append(f"{label}: one story per contributor.")
    for story in item.get("stories", []):
        if story.get("author") not in contributors:
            problems.append(f'{label}: story author "{story.get("author")}" isn\'t in the contributors.')
        if not story.get("text", "").strip() or len(story["text"]) > CraftStory.MAX_LENGTH:
            problems.append(f"{label}: story texts must be 1 to {CraftStory.MAX_LENGTH} characters.")
        check_date(f"{label}, story", story, problems)
    for comment in item.get("comments", []):
        if comment.get("author") not in contributors:
            problems.append(f'{label}: comment author "{comment.get("author")}" isn\'t in the contributors.')
        if not comment.get("text", "").strip() or len(comment["text"]) > Comment.MAX_LENGTH:
            problems.append(f"{label}: comment texts must be 1 to {Comment.MAX_LENGTH} characters.")
        check_date(f"{label}, comment", comment, problems)
        for report in comment.get("reports", []):
            if report.get("reporter") not in contributors or report.get("reporter") == comment.get("author"):
                problems.append(f"{label}: a comment report needs a contributor other than the comment's author.")
            if report.get("reason") not in Report.Reason.values:
                problems.append(f'{label}: report reason "{report.get("reason")}" is unknown.')
    for report in item.get("reports", []):
        if report.get("reporter") not in contributors or report.get("reporter") == item.get("author"):
            problems.append(f"{label}: a report needs a contributor other than the author.")
        if report.get("reason") not in Report.Reason.values:
            problems.append(f'{label}: report reason "{report.get("reason")}" is unknown.')
    for _, key, _ in TERM_LISTS:
        text = item.get(key, "")
        if not isinstance(text, str):
            problems.append(f'{label}: "{key}" must be comma separated text.')
        elif any(len(name.strip()) > TERM_NAME_LENGTH for name in text.split(",")):
            problems.append(f'{label}: names in "{key}" can be at most {TERM_NAME_LENGTH} characters.')
    if with_photos:
        check_photos(label, item, photo_dir, problems)


def term_names(item, key):
    return parse_names(item.get(key, ""), TERM_NAME_LENGTH, key)


def glossary_entry(value):
    if isinstance(value, str):
        return value, None
    if isinstance(value, dict):
        return value.get("description", ""), value.get("kind_of")
    return None, None


def check_glossary(data, problems):
    glossary = data.get("glossary", {})
    if not isinstance(glossary, dict) or set(glossary) - set(GLOSSARY_MODELS):
        problems.append('Glossary: must be an object with "techniques", "tools" and "materials".')
        return
    materials = glossary.get("materials", {})
    for section, entries in glossary.items():
        if not isinstance(entries, dict):
            problems.append(f'Glossary "{section}": must be an object of names and descriptions.')
            continue
        for name, value in entries.items():
            description, kind_of = glossary_entry(value)
            if not isinstance(description, str) or len(description) > Material.MAX_DESCRIPTION:
                problems.append(f'Glossary "{name}": the description must be text of at most {Material.MAX_DESCRIPTION} characters.')
            if kind_of is None:
                continue
            if section != "materials":
                problems.append(f'Glossary "{name}": only materials can be a kind of another.')
            elif kind_of == name or kind_of not in materials:
                problems.append(f'Glossary "{name}": "{kind_of}" must be another material in the glossary.')
            elif glossary_entry(materials[kind_of])[1]:
                problems.append(f'Glossary "{name}": "{kind_of}" is itself a kind of another material.')


def apply_glossary(data):
    changed = 0
    for section, entries in data.get("glossary", {}).items():
        model = GLOSSARY_MODELS[section]
        for name, value in entries.items():
            description, kind_of = glossary_entry(value)
            entry = model.objects.filter(name__iexact=name).first()
            if entry is None:
                continue
            fields = []
            if description and not entry.description:
                entry.description = description
                fields.append("description")
            if kind_of and model is Material and entry.parent_id is None:
                parent = Material.objects.filter(name__iexact=kind_of).first()
                if parent is not None:
                    entry.parent = parent
                    try:
                        entry.clean()
                        fields.append("parent")
                    except ValidationError:
                        entry.parent = None
            if fields:
                entry.save(update_fields=fields)
                changed += 1
    return changed


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def check_date(label, item, problems):
    if "date" not in item:
        return
    day = parse_date(item["date"])
    if day is None:
        problems.append(f'{label}: "date" must be a date like "2026-11-05".')
    elif day > timezone.localdate():
        problems.append(f'{label}: "date" can\'t be in the future.')


def moment(item, offset=0):
    day = parse_date(item.get("date"))
    if day is None:
        return None
    hour = 9 + offset % 10
    return timezone.make_aware(datetime.combine(day, time(hour, (offset * 7) % 60)))


def check_social(data, contributors, problems):
    social = data.get("social", {})
    if not isinstance(social, dict):
        problems.append('Social: must be an object.')
        return
    authors = {item.get("name"): item.get("author") for item in data["crafts"] if isinstance(item, dict)}
    for entry in social.get("follows", []):
        if entry.get("follower") not in contributors or entry.get("followed") not in contributors:
            problems.append(f"Social follow {entry}: both must be contributors.")
        elif entry["follower"] == entry["followed"]:
            problems.append(f'Social follow: "{entry["follower"]}" can\'t follow themselves.')
        check_date("Social follow", entry, problems)
    for key in ["craft_follows", "appreciations"]:
        for entry in social.get(key, []):
            if entry.get("user") not in contributors or entry.get("craft") not in authors:
                problems.append(f"Social {key} {entry}: needs a contributor and a sample craft.")
            elif authors[entry["craft"]] == entry["user"]:
                problems.append(f'Social {key}: "{entry["user"]}" can\'t do this on their own craft.')
            check_date(f"Social {key}", entry, problems)
    names = set()
    for entry in social.get("collections", []):
        key = (entry.get("owner"), str(entry.get("name", "")).casefold())
        if entry.get("owner") not in contributors or not entry.get("name"):
            problems.append(f"Social collection {entry.get('name')}: needs an owner and a name.")
        if key in names:
            problems.append(f'Social collection "{entry.get("name")}": listed twice for the same owner.')
        names.add(key)
        unknown = [name for name in entry.get("crafts", []) if name not in authors]
        if unknown:
            problems.append(f'Social collection "{entry.get("name")}": unknown crafts {", ".join(unknown)}.')
        check_date("Social collection", entry, problems)


def validate(data, photo_dir, with_photos=True):
    problems = []
    check_glossary(data, problems)
    contributors = check_contributors(data, problems)
    check_social(data, contributors, problems)
    seen = set()
    for number, item in enumerate(data["crafts"], start=1):
        if not isinstance(item, dict):
            problems.append(f"Craft {number}: must be an object.")
            continue
        label = f'Craft {number} ("{item.get("name", "")}")'
        key = (item.get("name"), item.get("author"))
        if key in seen:
            problems.append(f"{label}: listed twice for the same author.")
        seen.add(key)
        check_craft(label, item, contributors, Path(photo_dir), with_photos, problems)
    return problems


def coordinate(value):
    return Decimal(str(value)).quantize(COORDINATE_STEP)


def category_for(item, author, counts):
    if item.get("category"):
        return Category.objects.get(name=item["category"])
    name = item["suggest_category"]
    category = Category.objects.filter(name__iexact=name).first()
    if category is None:
        category = Category.objects.create(name=name, status=Category.Status.PENDING, suggested_by=author)
        counts["suggested categories"] += 1
    return category


def measurement_rows(item):
    return [
        {
            "kind": measurement["kind"],
            "value": to_base(measurement["value"], measurement["unit"]),
            "unit": measurement["unit"],
            "approximate": bool(measurement.get("approximate", False)),
        }
        for measurement in item.get("measurements", [])
    ]


def add_craft(item, users, photo_dir, with_photos, counts, saved_files):
    author = users[item["author"]]
    craft = Craft(
        name=item["name"],
        description=item["description"],
        maker_name=item.get("maker_name", ""),
        how_made=item["how_made"],
        culture=item["culture"],
        category=category_for(item, author, counts),
        country=item["country"],
        latitude=coordinate(item["latitude"]),
        longitude=coordinate(item["longitude"]),
        location_precision=item.get("precision", "exact"),
        region_name=item.get("region_name", ""),
        size=item.get("size", ""),
        year_precision=item.get("year_precision", ""),
        year_from=item.get("year_from"),
        year_to=item.get("year_to"),
        attributes=item.get("attributes", {}),
        author=author,
    )
    try:
        craft.full_clean()
    except ValidationError as error:
        raise SampleDataError([f'Craft "{item["name"]}": {"; ".join(error.messages)}'])
    craft.save()
    if moment(item) is not None:
        Craft.objects.filter(pk=craft.pk).update(created_at=moment(item))
    craft.materials.set(get_or_create_materials(item["materials"]))
    for field, key, model in TERM_LISTS:
        getattr(craft, field).set(get_or_create_terms(model, term_names(item, key)))
    craft.colors.set(Color.objects.filter(name__in=item.get("colors", [])))
    for order, part in enumerate(item.get("parts", [])):
        new_part = CraftPart.objects.create(craft=craft, name=part["name"], order=order)
        new_part.materials.set(get_or_create_materials(part["materials"]))
    for measurement in measurement_rows(item):
        Measurement.objects.create(craft=craft, **measurement)
    for source in item.get("sources", []):
        Source.objects.create(craft=craft, url=source.get("url", ""), description=source.get("description", ""))
    if with_photos:
        for order, photo in enumerate(item["photos"]):
            with (photo_dir / photo["file"]).open("rb") as handle:
                image = resize_photo(File(handle, name=photo["file"]))
            new_photo = Photo.objects.create(
                craft=craft, image=image, alt_text=photo["alt"], caption=caption(photo["credit"]), order=order
            )
            saved_files.append(new_photo.image.name)
            counts["photos"] += 1
    for report in item.get("reports", []):
        Report.objects.create(
            craft=craft, reporter=users[report["reporter"]], reason=report["reason"], comment=report.get("comment", "")
        )
        counts["reports"] += 1
    counts["crafts"] += 1


def load(data, photo_dir, with_photos=True):
    photo_dir = Path(photo_dir)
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


def login_password():
    return getattr(settings, "SAMPLE_LOGIN_PASSWORD", "")


def managed(user, contributor):
    if not user.has_usable_password():
        return True
    password = login_password()
    return bool(contributor.get("login") and password and user.check_password(password))


def add_all(data, photo_dir, with_photos, saved_files):
    counts = Counter()
    users = {}
    for contributor in data["contributors"]:
        user, created = User.objects.get_or_create(username=contributor["username"])
        password = login_password() if contributor.get("login") else ""
        if created:
            if password:
                user.set_password(password)
            else:
                user.set_unusable_password()
            counts["contributors"] += 1
        elif password and not user.has_usable_password():
            user.set_password(password)
            user.save(update_fields=["password"])
        if created or managed(user, contributor):
            changed = created
            for field in NAME_FIELDS:
                value = contributor.get(field, "")
                if getattr(user, field) != value:
                    setattr(user, field, value)
                    changed = True
            if changed:
                user.save()
        users[user.username] = user
    for item in data["crafts"]:
        if Craft.objects.filter(name=item["name"], author=users[item["author"]]).exists():
            continue
        add_craft(item, users, photo_dir, with_photos, counts, saved_files)
    counts["descriptions"] += apply_glossary(data)
    apply_social(data, users, counts)
    return counts


def sample_users(data):
    contributors = {contributor.get("username", ""): contributor for contributor in data["contributors"]}
    users = User.objects.filter(username__in=list(contributors), username__startswith=USERNAME_PREFIX)
    return [user for user in users if managed(user, contributors[user.username])]


def set_date(model, pk, field, value):
    if value is not None:
        model.objects.filter(pk=pk).update(**{field: value})


def backdate_activity(activity_row, when):
    if activity_row is not None and when is not None:
        Activity.objects.filter(pk=activity_row.pk).update(created_at=when, read=True)


def sample_crafts(data, users):
    crafts = {}
    for item in data["crafts"]:
        author = users.get(item["author"])
        craft = Craft.objects.filter(name=item["name"], author=author).first() if author else None
        if craft is not None:
            crafts[item["name"]] = (craft, item)
    return crafts


def apply_stories_and_comments(craft, item, users, counts, update_text):
    for offset, entry in enumerate(item.get("stories", [])):
        author = users.get(entry["author"])
        if author is None:
            continue
        story = CraftStory.objects.filter(craft=craft, author=author).first()
        if story is None:
            story = CraftStory.objects.create(craft=craft, author=author, text=entry["text"])
            counts["stories"] += 1
            set_date(CraftStory, story.pk, "created_at", moment(entry, offset))
        elif update_text:
            when = moment(entry, offset)
            changed = False
            if story.text != entry["text"]:
                story.text = entry["text"]
                story.save(update_fields=["text", "updated_at"])
                changed = True
            if when is not None and story.created_at != when:
                set_date(CraftStory, story.pk, "created_at", when)
                changed = True
            if changed:
                counts["stories updated"] += 1
    for offset, entry in enumerate(item.get("comments", [])):
        author = users.get(entry["author"])
        if author is None or Comment.objects.filter(craft=craft, author=author, text=entry["text"]).exists():
            continue
        comment = Comment.objects.create(craft=craft, author=author, text=entry["text"])
        counts["comments"] += 1
        when = moment(entry, offset)
        set_date(Comment, comment.pk, "created_at", when)
        backdate_activity(activity.commented(comment), when)
        for report in entry.get("reports", []):
            reporter = users.get(report["reporter"])
            if reporter is not None:
                Report.objects.create(
                    craft_comment=comment, reporter=reporter, reason=report["reason"], comment=report.get("comment", "")
                )
                counts["reports"] += 1


def apply_social(data, users, counts, update_text=False):
    crafts = sample_crafts(data, users)
    for craft, item in crafts.values():
        apply_stories_and_comments(craft, item, users, counts, update_text)
    social = data.get("social", {})
    for offset, entry in enumerate(social.get("follows", [])):
        follower, followed = users.get(entry["follower"]), users.get(entry["followed"])
        if follower is None or followed is None:
            continue
        follow, created = Follow.objects.get_or_create(follower=follower, followed=followed)
        if created:
            counts["follows"] += 1
            set_date(Follow, follow.pk, "created_at", moment(entry, offset))
            backdate_activity(activity.followed(followed, follower), moment(entry, offset))
    for key, model, record in [
        ("craft_follows", CraftFollow, activity.craft_followed),
        ("appreciations", Appreciation, activity.appreciated),
    ]:
        for offset, entry in enumerate(social.get(key, [])):
            user = users.get(entry["user"])
            if user is None or entry["craft"] not in crafts:
                continue
            craft = crafts[entry["craft"]][0]
            row, created = model.objects.get_or_create(user=user, craft=craft)
            if created:
                counts["followed crafts" if model is CraftFollow else "appreciations"] += 1
                set_date(model, row.pk, "created_at", moment(entry, offset))
                backdate_activity(record(craft, user), moment(entry, offset))
    for entry in social.get("collections", []):
        owner = users.get(entry["owner"])
        if owner is None:
            continue
        collection = Collection.objects.filter(owner=owner, name__iexact=entry["name"]).first()
        if collection is None:
            collection = Collection.objects.create(owner=owner, name=entry["name"], public=bool(entry.get("public")))
            counts["collections"] += 1
            set_date(Collection, collection.pk, "created_at", moment(entry))
        for offset, name in enumerate(entry.get("crafts", [])):
            if name not in crafts:
                continue
            item, created = CollectionItem.objects.get_or_create(collection=collection, craft=crafts[name][0])
            if created:
                set_date(CollectionItem, item.pk, "added_at", moment(entry, offset + 1))


@transaction.atomic
def remove(data):
    users = sample_users(data)
    counts = Counter()
    crafts = Craft.objects.filter(author__in=users)
    counts["photos"] = Photo.objects.filter(craft__in=crafts).count()
    counts["crafts"] = crafts.count()
    suggested = list(
        Category.objects.filter(status=Category.Status.PENDING, suggested_by__in=users).values_list("pk", flat=True)
    )
    crafts.delete()
    counts["contributors"] = User.objects.filter(pk__in=[user.pk for user in users]).delete()[1].get("auth.User", 0)
    counts["suggested categories"] = Category.objects.filter(pk__in=suggested, crafts__isnull=True).delete()[1].get(
        "craft1.Category", 0
    )
    return counts


def update_craft(craft, item, old_materials):
    changed = False
    when = moment(item)
    if when is not None and craft.created_at != when:
        craft.created_at = when
        Craft.objects.filter(pk=craft.pk).update(created_at=when)
        changed = True
    for field, value in [
        ("maker_name", item.get("maker_name", "")),
        ("size", item.get("size", "")),
        ("year_precision", item.get("year_precision", "")),
        ("year_from", item.get("year_from")),
        ("year_to", item.get("year_to")),
        ("attributes", item.get("attributes", {})),
    ]:
        if getattr(craft, field) != value:
            setattr(craft, field, value)
            changed = True
    if changed:
        try:
            craft.full_clean()
        except ValidationError as error:
            raise SampleDataError([f'Craft "{item["name"]}": {"; ".join(error.messages)}'])
        craft.save()
    for field, key, model in TERM_LISTS:
        wanted = set(get_or_create_terms(model, term_names(item, key)))
        if wanted != set(getattr(craft, field).all()):
            getattr(craft, field).set(wanted)
            changed = True
    targets = [(craft, item["materials"])]
    for part in item.get("parts", []):
        found = craft.parts.filter(name__iexact=part["name"]).first()
        if found is not None:
            targets.append((found, part["materials"]))
    for target, names in targets:
        wanted = set(get_or_create_materials(names))
        current = set(target.materials.all())
        if wanted != current:
            old_materials.update(material.pk for material in current - wanted)
            target.materials.set(wanted)
            changed = True
    wanted = {tuple(row.values()) for row in measurement_rows(item)}
    current = {
        (measurement.kind, measurement.value, measurement.unit, measurement.approximate)
        for measurement in craft.measurements.all()
    }
    if wanted != current:
        craft.measurements.all().delete()
        for row in measurement_rows(item):
            Measurement.objects.create(craft=craft, **row)
        changed = True
    for photo, entry in zip(craft.photos.order_by("order", "pk"), item.get("photos", [])):
        credit = entry.get("credit", {})
        if any(not str(credit.get(field, "")).strip() for field in CREDIT_FIELDS):
            continue
        if photo.caption != caption(credit):
            photo.caption = caption(credit)
            photo.save(update_fields=["caption"])
            changed = True
    return changed


@transaction.atomic
def update(data, photo_dir=SAMPLE_DIR / "photos"):
    problems = validate(data, Path(photo_dir), with_photos=False)
    if problems:
        raise SampleDataError(problems)
    users = {user.username: user for user in sample_users(data)}
    counts = Counter()
    old_materials = set()
    for item in data["crafts"]:
        author = users.get(item["author"])
        craft = Craft.objects.filter(name=item["name"], author=author).first() if author else None
        if craft is not None and update_craft(craft, item, old_materials):
            counts["crafts"] += 1
    unused = Material.objects.filter(
        pk__in=old_materials, crafts__isnull=True, craft_parts__isnull=True, kinds__isnull=True
    )
    counts["materials"] = unused.delete()[1].get("craft1.Material", 0)
    counts["descriptions"] = apply_glossary(data)
    apply_social(data, users, counts, update_text=True)
    return counts


def plural(count, singular, plural_form):
    return f"{count} {singular if count == 1 else plural_form}"


def update_summary(counts):
    parts = []
    if counts["crafts"]:
        parts.append(f"updated {plural(counts['crafts'], 'craft', 'crafts')}")
    if counts["materials"]:
        parts.append(f"removed {plural(counts['materials'], 'unused material', 'unused materials')}")
    if counts["descriptions"]:
        parts.append(f"filled in {plural(counts['descriptions'], 'glossary entry', 'glossary entries')}")
    if counts["stories updated"]:
        parts.append(f"updated {plural(counts['stories updated'], 'story', 'stories')}")
    added = sum(counts[key] for key in SOCIAL_KEYS) + counts["reports"]
    if added:
        parts.append(f"added {plural(added, 'story, comment or other social item', 'stories, comments and other social items')}")
    if not parts:
        return "Nothing to update: the sample crafts match the sample data."
    message = ", ".join(parts)
    return message[0].upper() + message[1:] + "."


def write_credits(data, path):
    rows = []
    problems = []
    for item in data["crafts"]:
        for photo in item.get("photos", []):
            credit = photo.get("credit", {})
            if any(not str(credit.get(field, "")).strip() for field in CREDIT_FIELDS):
                problems.append(f'Craft "{item.get("name")}": photo "{photo.get("file")}" has no complete credit.')
                continue
            rows.append(
                f'| {photo["file"]} | {item["name"]} | {credit["author"]} | {credit["license"]} | <{credit["source"]}> |'
            )
    if problems:
        raise SampleDataError(problems)
    lines = [
        "# Photo credits",
        "",
        "The sample crafts (`python manage.py load_sample_data`) use these photos. Each one is shown on the craft page with this credit as its caption.",
        "",
        "| File | Craft | Author | License | Source |",
        "| --- | --- | --- | --- | --- |",
        *rows,
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8", newline="\r\n")
    return len(rows)


def summary(counts, verb):
    parts = [
        f"{counts[key]} {singular if counts[key] == 1 else plural}"
        for key, (singular, plural) in NAMES.items()
        if counts[key]
    ]
    if not parts:
        return "Nothing to add: the sample data is already loaded." if verb == "Added" else "Nothing to remove."
    return f"{verb} " + ", ".join(parts) + "."
