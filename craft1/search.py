import re
import unicodedata

from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector, TrigramWordSimilarity
from django.db.models import Case, F, IntegerField, Q, TextField, Value, When

SPECIAL = str.maketrans({"ı": "i", "İ": "I", "ß": "ss", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "đ": "d", "ł": "l", "Ł": "L"})
TERM = re.compile(r"\w+")
CONFIG = "simple"
SIMILARITY = 0.5
MAX_MATCHES = 2


def normalize(text):
    text = str(text or "").translate(SPECIAL)
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char)).lower()


def terms(text):
    return TERM.findall(normalize(text))


def person(user):
    if user is None:
        return ""
    return user.get_full_name() or user.username


def details(craft):
    return " ".join(f"{name} {value}" for name, value in (craft.attributes or {}).items())


def weighted_texts(craft):
    materials = [material.name for material in craft.materials.all()]
    parts = []
    for part in craft.parts.all():
        parts.append(part.name)
        parts.extend(material.name for material in part.materials.all())
    return {
        "A": craft.name,
        "B": " ".join([*materials, *parts, craft.technique, craft.tools, craft.maker_name]),
        "C": " ".join([
            details(craft),
            craft.category.name,
            str(craft.country.name),
            craft.region_name,
            person(craft.author),
            " ".join(str(measurement) for measurement in craft.measurements.all()),
            craft.date_made,
        ]),
        "D": " ".join([craft.description, craft.how_made, craft.culture]),
    }


def rebuild(pk):
    from .models import Craft

    craft = (
        Craft.objects.select_related("category", "author")
        .prefetch_related("materials", "parts__materials", "measurements")
        .filter(pk=pk)
        .first()
    )
    if craft is None:
        return
    vector = None
    for weight, text in weighted_texts(craft).items():
        part = SearchVector(Value(normalize(text), output_field=TextField()), weight=weight, config=CONFIG)
        vector = part if vector is None else vector + part
    Craft.objects.filter(pk=pk).update(search_name=normalize(craft.name), search_vector=vector)


def rebuild_many(pks):
    for pk in set(pks):
        rebuild(pk)


def rebuild_all():
    from .models import Craft

    pks = list(Craft.objects.values_list("pk", flat=True))
    rebuild_many(pks)
    return len(pks)


def search(crafts, text):
    words = terms(text)
    if not words:
        return crafts
    phrase = " ".join(words)
    query = SearchQuery(" & ".join(f"{word}:*" for word in words), search_type="raw", config=CONFIG)
    return (
        crafts.annotate(
            name_hit=Case(When(search_name__contains=phrase, then=Value(1)), default=Value(0), output_field=IntegerField()),
            rank=SearchRank(F("search_vector"), query),
            similarity=TrigramWordSimilarity(Value(phrase), "search_name"),
        )
        .filter(Q(search_vector=query) | Q(search_name__contains=phrase) | Q(similarity__gt=SIMILARITY))
        .order_by("-name_hit", F("rank").desc(nulls_last=True), "-similarity", "name", "pk")
    )


def found(field_text, words):
    field_words = terms(field_text)
    return any(any(word_in_field.startswith(word) for word_in_field in field_words) for word in words)


def matched_in(craft, text):
    words = terms(text)
    if not words or found(craft.name, words) or " ".join(words) in normalize(craft.name):
        return []
    labels = []

    def check(label, field_text):
        if len(labels) < MAX_MATCHES and found(field_text, words):
            labels.append(label)

    for material in craft.materials.all():
        check(f"material: {material.name}", material.name)
    for part in craft.parts.all():
        names = ", ".join(material.name for material in part.materials.all())
        check(f"part: {part.name} ({names})" if names else f"part: {part.name}", f"{part.name} {names}")
    check(f"technique: {craft.technique}", craft.technique)
    check("tools", craft.tools)
    check(f"maker: {craft.maker_name}", craft.maker_name)
    for name, value in (craft.attributes or {}).items():
        check(f"detail: {name}", f"{name} {value}")
    check(f"category: {craft.category.name}", craft.category.name)
    check(f"country: {craft.country.name}", str(craft.country.name))
    check(f"region: {craft.region_name}", craft.region_name)
    check(f"added by {person(craft.author)}", person(craft.author))
    check("culture", craft.culture)
    check("description", craft.description)
    check("how it was made", craft.how_made)
    return labels
