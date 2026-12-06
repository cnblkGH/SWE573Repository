import uuid
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.core.exceptions import ValidationError
from django.core.validators import (
    MaxLengthValidator,
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
)
from django.db import models
from django.db.models import Case, Count, F, IntegerField, OuterRef, Q, Subquery, Value, When
from django.db.models.functions import Coalesce, Lower
from django.db.models.signals import post_delete
from django.urls import reverse
from django.utils import timezone
from django.dispatch import receiver
from django_countries.fields import CountryField

from .dates import describe, normalize, problems
from .units import LENGTH_UNITS, WEIGHT_UNITS, from_base, plain, units_for


class Category(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    name = models.CharField(max_length=50)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    suggested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="suggested_categories",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [
            # "Pottery" and "pottery" can't both exist, but the name keeps its case
            models.UniqueConstraint(
                Lower("name"),
                name="unique_category_name_ci",
                violation_error_message="A category with this name already exists.",
            ),
        ]

    def __str__(self):
        return self.name


class Term(models.Model):
    MAX_DESCRIPTION = 500

    description = models.TextField(
        blank=True,
        max_length=MAX_DESCRIPTION,
        validators=[MaxLengthValidator(MAX_DESCRIPTION)],
        help_text="One or two sentences for visitors who don't know the word.",
    )

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.name = " ".join(self.name.split())
        self.description = self.description.strip()
        super().save(*args, **kwargs)


class MaterialQuerySet(models.QuerySet):
    def grouped(self):
        """Each broader material followed by its kinds, the rest in between by name."""
        return self.annotate(
            group_name=Lower(Coalesce("parent__name", "name")),
            is_kind=Case(When(parent__isnull=True, then=Value(0)), default=Value(1)),
            lower_name=Lower("name"),
        ).order_by("group_name", "is_kind", "lower_name")


class Material(Term):
    name = models.CharField(max_length=50)
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="kinds",
        verbose_name="kind of",
        help_text='The broader material, e.g. "Wood" for "Birch wood". Only one level: the broader material can\'t be a kind of another.',
    )

    objects = MaterialQuerySet.as_manager()

    class Meta(Term.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_material_name_ci",
                violation_error_message="This material already exists.",
            ),
            models.CheckConstraint(
                condition=~Q(parent=F("pk")),
                name="material_not_kind_of_itself",
                violation_error_message="A material can't be a kind of itself.",
            ),
        ]

    def clean(self):
        super().clean()
        parent = self.parent
        if parent is None:
            return
        if self.pk and parent.pk == self.pk:
            raise ValidationError({"parent": "A material can't be a kind of itself."})
        if parent.parent_id:
            raise ValidationError({
                "parent": f"{parent} is itself a kind of {parent.parent}. Choose a material that isn't a kind of another."
            })
        if self.pk and self.kinds.exists():
            raise ValidationError({
                "parent": f"{self} has kinds of its own, so it can't be a kind of another material."
            })


class Technique(Term):
    name = models.CharField(max_length=100)

    class Meta(Term.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_technique_name_ci",
                violation_error_message="This technique already exists.",
            ),
        ]


class Tool(Term):
    name = models.CharField(max_length=100)

    class Meta(Term.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_tool_name_ci",
                violation_error_message="This tool already exists.",
            ),
        ]


HEX_COLOR = r"^#[0-9a-f]{6}$"


class Color(models.Model):
    """A colour from the fixed list that crafts can be tagged with."""

    name = models.CharField(max_length=30)
    # only used to draw the swatch, users pick colours by name
    hex = models.CharField(
        max_length=7,
        validators=[
            RegexValidator(HEX_COLOR, 'Use a lowercase hex colour such as "#ff0000".')
        ],
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_color_name_ci",
                violation_error_message="This colour already exists.",
            ),
            models.CheckConstraint(
                condition=Q(hex__regex=HEX_COLOR),
                name="color_hex_format",
            ),
        ]

    def __str__(self):
        return self.name


REGION_STEP = Decimal("0.1")


def public_point(latitude, longitude, precision):
    if latitude is None or longitude is None:
        return None, None
    latitude = Decimal(str(latitude))
    longitude = Decimal(str(longitude))
    if precision == "region":
        latitude = latitude.quantize(REGION_STEP, rounding=ROUND_HALF_UP)
        longitude = longitude.quantize(REGION_STEP, rounding=ROUND_HALF_UP)
    return latitude, longitude


class VisibleToQuerySet(models.QuerySet):
    """Shared by crafts and stories: both have `is_hidden` and an `author`."""

    def visible_to(self, user):
        """Not hidden, plus the user's own hidden ones.
        Staff see everything, they need to see hidden content to moderate it."""
        if user is not None and user.is_authenticated:
            if user.is_staff:
                return self.all()
            return self.filter(Q(is_hidden=False) | Q(author=user))
        return self.filter(is_hidden=False)


class CraftQuerySet(VisibleToQuerySet):

    def with_appreciations(self):
        counts = (
            Appreciation.objects.filter(craft=OuterRef("pk"))
            .order_by()
            .values("craft")
            .annotate(total=Count("pk"))
            .values("total")[:1]
        )
        return self.annotate(appreciation_count=Coalesce(Subquery(counts, output_field=IntegerField()), Value(0)))

    def with_material(self, material):
        """Crafts that use the material or one of its kinds, either directly or in
        one of their parts. distinct() because a craft can match through several parts."""
        ids = [material.pk, *material.kinds.values_list("pk", flat=True)]
        return self.filter(
            Q(materials__in=ids) | Q(parts__materials__in=ids)
        ).distinct()


class Craft(models.Model):
    class YearPrecision(models.TextChoices):
        NOT_GIVEN = "", "Not given"
        EXACT = "exact", "Exact year"
        AROUND = "around", "Around a year"
        BETWEEN = "between", "Between two years"
        CENTURY = "century", "A century"
        UNKNOWN = "unknown", "Unknown"

    class LocationPrecision(models.TextChoices):
        EXACT = "exact", "Exact location"
        REGION = "region", "Region or city only"

    name = models.CharField(max_length=200)
    description = models.TextField()
    maker_name = models.CharField(max_length=150, blank=True)
    how_made = models.TextField()
    techniques = models.ManyToManyField(Technique, blank=True, related_name="crafts")
    tools = models.ManyToManyField(Tool, blank=True, related_name="crafts")
    materials = models.ManyToManyField(Material, related_name="crafts")
    culture = models.TextField()
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="crafts"
    )
    colors = models.ManyToManyField(Color, blank=True, related_name="crafts")
    country = CountryField()

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    location_precision = models.CharField(
        max_length=10,
        choices=LocationPrecision.choices,
        default=LocationPrecision.EXACT,
    )
    region_name = models.CharField(max_length=150, blank=True)
    public_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, editable=False)
    public_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, editable=False)

    size = models.CharField(max_length=100, blank=True)
    year_precision = models.CharField(max_length=10, choices=YearPrecision.choices, blank=True, default="")
    year_from = models.PositiveIntegerField(null=True, blank=True)
    year_to = models.PositiveIntegerField(null=True, blank=True)

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="crafts",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    changed_at = models.DateTimeField(null=True, blank=True, editable=False)

    is_hidden = models.BooleanField(default=False)
    hidden_reason = models.TextField(blank=True)

    # Extra details as name/value pairs, e.g. {"Knots per cm²": "36", "Firing": "wood kiln"}.
    # Shown on the craft page, not filtered.
    attributes = models.JSONField(default=dict, blank=True)

    search_name = models.CharField(max_length=200, blank=True, default="", editable=False)
    search_vector = SearchVectorField(null=True, editable=False)

    MAX_ATTRIBUTES = 20
    MAX_ATTRIBUTE_NAME_LENGTH = 50
    MAX_ATTRIBUTE_VALUE_LENGTH = 200

    objects = CraftQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            # the map and visible_to() query on these all the time
            models.Index(fields=["latitude", "longitude"], name="craft_location_idx"),
            models.Index(fields=["is_hidden"], name="craft_is_hidden_idx"),
            models.Index(fields=["public_latitude", "public_longitude"], name="craft_public_location_idx"),
            GinIndex(fields=["search_vector"], name="craft_search_vector_idx"),
        ]
        constraints = [
            # validators only run in forms, these also stop bad data from scripts / the shell
            models.CheckConstraint(
                condition=Q(latitude__gte=-90, latitude__lte=90),
                name="craft_latitude_range",
            ),
            models.CheckConstraint(
                condition=Q(longitude__gte=-180, longitude__lte=180),
                name="craft_longitude_range",
            ),
            models.CheckConstraint(
                condition=Q(year_from__isnull=True) | Q(year_to__isnull=True) | Q(year_to__gte=F("year_from")),
                name="craft_year_range",
            ),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("craft_detail", args=[self.pk])

    def save(self, *args, **kwargs):
        self.public_latitude, self.public_longitude = public_point(
            self.latitude, self.longitude, self.location_precision
        )
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = {*update_fields, "public_latitude", "public_longitude"}
        super().save(*args, **kwargs)

    def public_location(self):
        """
        The location that may be shown to visitors (NFR-06). With region precision
        the coordinates are rounded to 1 decimal (about 10 km), so the exact spot
        never leaves the server. Templates and JSON use this, never latitude/longitude.
        """
        latitude, longitude = public_point(self.latitude, self.longitude, self.location_precision)
        return {
            "latitude": float(latitude),
            "longitude": float(longitude),
            # the map draws a pin for "exact" and a circle for "region" (wireframe 2)
            "precision": self.location_precision,
            "region_name": self.region_name,
        }

    @property
    def date_made(self):
        return describe(self.year_precision, self.year_from, self.year_to)

    def clean(self):
        super().clean()
        found = {}
        try:
            self.clean_attributes()
        except ValidationError as error:
            found.update(error.message_dict)
        self.year_from, self.year_to = normalize(self.year_precision, self.year_from, self.year_to)
        found.update(problems(self.year_precision, self.year_from, self.year_to, timezone.now().year))
        if found:
            raise ValidationError(found)

    def clean_attributes(self):
        attributes = self.attributes
        if not isinstance(attributes, dict):
            raise ValidationError(
                {"attributes": 'Attributes must be name/value pairs, e.g. {"Length": "2 m"}.'}
            )
        if len(attributes) > self.MAX_ATTRIBUTES:
            raise ValidationError(
                {"attributes": f"Use at most {self.MAX_ATTRIBUTES} attributes."}
            )
        errors = []
        for name, value in attributes.items():
            # names are always strings in JSON, so only the value type needs checking
            if not name.strip():
                errors.append("Every attribute needs a name.")
            elif len(name) > self.MAX_ATTRIBUTE_NAME_LENGTH:
                errors.append(
                    f'"{name[:20]}...": names can be at most {self.MAX_ATTRIBUTE_NAME_LENGTH} characters.'
                )
            if not isinstance(value, str):
                errors.append(f'"{name}": the value must be text, not a number, list or object.')
            elif not value.strip():
                errors.append(f'"{name}": the value can\'t be empty.')
            elif len(value) > self.MAX_ATTRIBUTE_VALUE_LENGTH:
                errors.append(
                    f'"{name}": values can be at most {self.MAX_ATTRIBUTE_VALUE_LENGTH} characters.'
                )
        if errors:
            raise ValidationError({"attributes": errors})


class CraftPart(models.Model):
    """
    A part of a craft made of its own materials, e.g. a steel blade and a
    walnut handle. Only listed when its materials differ from the craft's own.
    """

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="parts")
    name = models.CharField(max_length=80)
    materials = models.ManyToManyField(Material, related_name="craft_parts")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        constraints = [
            # no "Handle" and "handle" on the same craft
            models.UniqueConstraint(
                Lower("name"),
                "craft",
                name="unique_part_name_per_craft_ci",
                violation_error_message="This craft already has a part with this name.",
            ),
        ]

    def __str__(self):
        # the admin already shows which craft it belongs to
        return self.name


class CraftStory(models.Model):
    """A registered user's own story about a craft. One per user per craft."""

    MAX_LENGTH = 3000

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="stories")
    # a story is personal, so it goes when the account goes (unlike crafts)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="craft_stories",
    )
    # max_length alone on a TextField only limits the form widget; the validator
    # also makes full_clean() (and so the admin and every model form) check it
    text = models.TextField(max_length=MAX_LENGTH, validators=[MaxLengthValidator(MAX_LENGTH)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_hidden = models.BooleanField(default=False)
    hidden_reason = models.TextField(blank=True)

    # Only checks the story itself. Stories are only shown on the craft page for now,
    # and that page already filters the craft with Craft.objects.visible_to().
    objects = VisibleToQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "craft stories"
        constraints = [
            # also counts hidden stories: the author edits a hidden story, not writes a second one
            models.UniqueConstraint(
                fields=["craft", "author"],
                name="one_story_per_user_per_craft",
                violation_error_message="You already wrote a story about this craft.",
            ),
        ]

    def __str__(self):
        # the admin and reports already say "Story:"
        return f"{self.author} on {self.craft}"

class Comment(models.Model):
    MAX_LENGTH = 1000

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="craft_comments",
    )
    text = models.TextField(max_length=MAX_LENGTH, validators=[MaxLengthValidator(MAX_LENGTH)])
    created_at = models.DateTimeField(auto_now_add=True)
    is_hidden = models.BooleanField(default=False)
    hidden_reason = models.TextField(blank=True)

    objects = VisibleToQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.author} on {self.craft}"

    def get_absolute_url(self):
        return f"{self.craft.get_absolute_url()}#comment-{self.pk}"


def photo_upload_path(instance, filename):
    """crafts/<craft id>/<random>.<ext>, so every upload gets a new unique name."""
    extension = Path(filename).suffix.lower()
    return f"crafts/{instance.craft_id}/{uuid.uuid4().hex}{extension}"


class Photo(models.Model):
    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to=photo_upload_path)
    caption = models.CharField(max_length=200, blank=True)
    # short description for screen readers, will be required in the craft form
    alt_text = models.CharField(max_length=250, blank=True)
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        # the file name makes every photo label unique, the order number alone didn't
        name = self.image.name.rsplit("/", 1)[-1] if self.image else "no file"
        return name


@receiver(post_delete, sender=Photo)
def delete_photo_file(sender, instance, **kwargs):
    # Django doesn't delete the file itself. This also runs when a craft is deleted,
    # since its photos are deleted with it. Uses the storage API (not os.remove),
    # so it keeps working with the database storage later (TD-08).
    if instance.image:
        instance.image.delete(save=False)


class Measurement(models.Model):
    class Kind(models.TextChoices):
        LENGTH = "length", "Length"
        WIDTH = "width", "Width"
        HEIGHT = "height", "Height"
        DEPTH = "depth", "Depth"
        DIAMETER = "diameter", "Diameter"
        WEIGHT = "weight", "Weight"

    class Unit(models.TextChoices):
        MM = "mm", "mm"
        CM = "cm", "cm"
        M = "m", "m"
        IN = "in", "in"
        G = "g", "g"
        KG = "kg", "kg"

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="measurements")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    value = models.DecimalField(max_digits=12, decimal_places=3)
    unit = models.CharField(max_length=2, choices=Unit.choices)
    approximate = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["craft", "kind"],
                name="measurement_one_per_kind",
                violation_error_message="Each measurement can only be given once.",
            ),
            models.CheckConstraint(condition=Q(value__gt=0), name="measurement_value_positive"),
            models.CheckConstraint(
                condition=(Q(kind="weight") & Q(unit__in=WEIGHT_UNITS))
                | (~Q(kind="weight") & Q(unit__in=LENGTH_UNITS)),
                name="measurement_unit_fits_kind",
            ),
        ]

    def clean(self):
        if self.kind and self.unit and self.unit not in units_for(self.kind):
            raise ValidationError({"unit": unit_error(self.kind)})

    @property
    def amount(self):
        return from_base(self.value, self.unit)

    @property
    def position(self):
        return self.Kind.values.index(self.kind)

    def __str__(self):
        about = "about " if self.approximate else ""
        return f"{self.get_kind_display()}: {about}{plain(self.amount)} {self.unit}"


def unit_error(kind):
    if kind == "weight":
        return "A weight is given in g or kg."
    return "A length is given in mm, cm, m or in."


class Source(models.Model):
    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="sources")
    url = models.URLField(blank=True)
    description = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(url="") | ~Q(description=""),
                name="source_has_url_or_description",
                violation_error_message="Add a link, a description, or both.",
            ),
        ]

    def __str__(self):
        return self.description or self.url


class Follow(models.Model):
    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="following_links"
    )
    followed = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="follower_links"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["follower", "followed"],
                name="follow_once",
                violation_error_message="You already follow this person.",
            ),
            models.CheckConstraint(
                condition=~Q(follower=F("followed")),
                name="follow_not_self",
                violation_error_message="You can't follow yourself.",
            ),
        ]

    def __str__(self):
        return f"{self.follower} follows {self.followed}"


class CraftFollow(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="craft_follows")
    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="follows")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "craft"],
                name="craft_follow_once",
                violation_error_message="You already follow this craft.",
            ),
        ]

    def __str__(self):
        return f"{self.user} follows {self.craft}"


class Appreciation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="appreciations")
    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="appreciations")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "craft"],
                name="appreciate_once",
                violation_error_message="You already appreciated this craft.",
            ),
        ]

    def __str__(self):
        return f"{self.user} appreciates {self.craft}"


class Activity(models.Model):
    class Kind(models.TextChoices):
        HIDDEN = "hidden", "Hidden by an admin"
        SHOWN = "shown", "Shown again"
        COMMENT = "comment", "New comment"
        APPRECIATION = "appreciation", "Appreciated"
        FOLLOW = "follow", "New follower"
        CRAFT_FOLLOW = "craft_follow", "Craft followed"

    MAX_TEXT = 300

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activities")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    text = models.CharField(max_length=MAX_TEXT)
    reason = models.TextField(blank=True)
    link = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "activities"
        indexes = [models.Index(fields=["user", "read"], name="activity_user_read_idx")]

    def __str__(self):
        return self.text


class Collection(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="collections")
    name = models.CharField(max_length=80)
    public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    crafts = models.ManyToManyField(Craft, through="CollectionItem", related_name="collections")

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "owner",
                name="unique_collection_name_per_owner_ci",
                violation_error_message="You already have a collection with this name.",
            ),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("collection_detail", args=[self.pk])

    def save(self, *args, **kwargs):
        self.name = " ".join(self.name.split())
        super().save(*args, **kwargs)


class CollectionItem(models.Model):
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="items")
    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="collection_items")
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-added_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["collection", "craft"], name="craft_once_per_collection"),
        ]

    def __str__(self):
        return f"{self.craft} in {self.collection}"
