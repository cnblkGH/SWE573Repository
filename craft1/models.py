import uuid
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django_countries.fields import CountryField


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


class Material(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_material_name_ci",
                violation_error_message="This material already exists.",
            ),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.name = self.name.strip()
        super().save(*args, **kwargs)


class CraftQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Crafts that are not hidden, plus the user's own hidden ones.
        Staff see everything, they need to see hidden crafts to moderate them."""
        if user is not None and user.is_authenticated:
            if user.is_staff:
                return self.all()
            return self.filter(Q(is_hidden=False) | Q(author=user))
        return self.filter(is_hidden=False)


class Craft(models.Model):
    class LocationPrecision(models.TextChoices):
        EXACT = "exact", "Exact location"
        REGION = "region", "Region or city only"

    name = models.CharField(max_length=200)
    description = models.TextField()
    maker_name = models.CharField(max_length=150, blank=True)
    how_made = models.TextField()
    technique = models.CharField(max_length=100, blank=True)
    tools = models.CharField(max_length=200, blank=True)
    materials = models.ManyToManyField(Material, related_name="crafts")
    culture = models.TextField()
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="crafts"
    )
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

    size = models.CharField(max_length=100, blank=True)
    year_made = models.PositiveIntegerField(null=True, blank=True)

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="crafts",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    is_hidden = models.BooleanField(default=False)
    hidden_reason = models.TextField(blank=True)

    objects = CraftQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            # the map and visible_to() query on these all the time
            models.Index(fields=["latitude", "longitude"], name="craft_location_idx"),
            models.Index(fields=["is_hidden"], name="craft_is_hidden_idx"),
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
        ]

    def __str__(self):
        return self.name

    def public_location(self):
        """
        The location that may be shown to visitors (NFR-06). With region precision
        the coordinates are rounded to 1 decimal (about 10 km), so the exact spot
        never leaves the server. Templates and JSON use this, never latitude/longitude.
        """
        latitude = self.latitude
        longitude = self.longitude
        if self.location_precision == self.LocationPrecision.REGION:
            step = Decimal("0.1")
            latitude = latitude.quantize(step, rounding=ROUND_HALF_UP)
            longitude = longitude.quantize(step, rounding=ROUND_HALF_UP)
        return {
            "latitude": float(latitude),
            "longitude": float(longitude),
            # the map draws a pin for "exact" and a circle for "region" (wireframe 2)
            "precision": self.location_precision,
            "region_name": self.region_name,
        }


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
            ),
        ]

    def __str__(self):
        return self.description or self.url

    def clean(self):
        # Same rule as the constraint, but as a form error instead of a database error.
        if not self.url and not self.description:
            raise ValidationError("Add a link, a description, or both.")
