# AI output 01: models.py and admin.py for #15

Raw reply from the AI assistant, saved unchanged except for adding code fences. The adapted version is in `craft1/`; the differences are explained in [AI_Development_Log.md](../AI_Development_Log.md), entry 1.

## craft1/models.py

```python
import uuid
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django_countries.fields import CountryField


class Category(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    name = models.CharField(max_length=50, unique=True)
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

    def __str__(self):
        return self.name


class Material(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Stored in lowercase so "Wool" and "wool" are the same material.
        self.name = self.name.strip().lower()
        super().save(*args, **kwargs)


class CraftQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Crafts that are not hidden, plus the user's own hidden ones."""
        if user is not None and user.is_authenticated:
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

    def __str__(self):
        return self.name

    def public_location(self):
        """
        The location that may be shown to visitors. With region precision the
        coordinates are rounded to 1 decimal (about 10 km), so the exact spot
        never leaves the server. Use this instead of latitude/longitude in
        templates and JSON.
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
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Photo {self.order} of {self.craft}"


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
```

## craft1/admin.py

```python
from django.contrib import admin

from .models import Category, Craft, Material, Photo, Source


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 1
    fields = ["image", "caption", "order"]


class SourceInline(admin.TabularInline):
    model = Source
    extra = 1
    fields = ["url", "description"]


@admin.register(Craft)
class CraftAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "country", "author", "is_hidden", "created_at"]
    list_filter = ["is_hidden", "category", "country", "location_precision"]
    search_fields = ["name", "culture", "maker_name", "technique"]
    filter_horizontal = ["materials"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [PhotoInline, SourceInline]
    fieldsets = [
        (None, {"fields": ["name", "category", "description", "author"]}),
        (
            "How it is made",
            {"fields": ["maker_name", "how_made", "technique", "tools", "materials"]},
        ),
        ("Culture", {"fields": ["culture"]}),
        (
            "Location",
            {
                "fields": [
                    "country",
                    ("latitude", "longitude"),
                    "location_precision",
                    "region_name",
                ]
            },
        ),
        ("Details", {"fields": ["size", "year_made"]}),
        ("Moderation", {"fields": ["is_hidden", "hidden_reason"]}),
        ("Dates", {"fields": ["created_at", "updated_at"]}),
    ]

    def save_model(self, request, obj, form, change):
        # A craft added in the admin belongs to the admin who added it,
        # unless an author was picked.
        if not change and obj.author is None:
            obj.author = request.user
        super().save_model(request, obj, form, change)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "status", "suggested_by", "created_at"]
    list_filter = ["status"]
    search_fields = ["name"]
    readonly_fields = ["created_at"]


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    search_fields = ["name"]
```

## Notes

- Install the packages with pip install django-countries Pillow and add "django_countries" to INSTALLED_APPS. ImageField needs Pillow.
- CheckConstraint uses condition=. Django 6 removed the old check= argument.
- public_location() returns floats, so the result can go straight into JsonResponse. It returns region_name for both precisions, and it may be empty.
- visible_to() doesn't give staff any extra access. Admins see hidden crafts through the Django admin, which doesn't use this method.
- Material.save() lowercases names. In the admin, a differently cased duplicate like "Wool" still passes the form check, because the check runs before save(), and then fails with a database error. Add a case-insensitive check to the form when you build it.
- The rule that a craft needs at least one material can't be enforced on a many-to-many field in the model. The admin requires one because the field isn't blank=True, but the craft form has to check it too. The same applies to photos (at least one, JPG or PNG, max 5 MB) and to resizing on upload. Those belong in the form, per NFR-07 and the Architecture document.
- Photo paths are crafts/<craft id>/<random>.<ext>, matching your Architecture document. The cleanup when a craft or photo is deleted isn't included yet.
- There's no alt_text on Photo, even though your US-06 acceptance criteria require alt text. Add the field or adjust the criteria before you run the first migration.
- In the admin, a new craft gets the logged-in admin as its author if you don't pick one.
- I couldn't run Django here, so I haven't tested this code. makemigrations followed by a quick add in the admin will show any problems.