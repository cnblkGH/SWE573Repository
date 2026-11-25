from io import BytesIO
from pathlib import Path

from django import forms
from django.core.files.base import ContentFile
from django.db.models import Q
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.utils import timezone
from PIL import Image, ImageOps

from .models import Category, Craft, Material, Photo

MAX_PHOTO_SIZE = 5 * 1024 * 1024
MAX_PHOTO_SIDE = 1600
MAX_PHOTOS = 10
PHOTO_FORMATS = {"JPEG", "PNG"}


class CraftForm(forms.ModelForm):
    class Meta:
        model = Craft
        fields = [
            "name",
            "description",
            "maker_name",
            "how_made",
            "technique",
            "tools",
            "materials",
            "culture",
            "category",
            "country",
            "size",
            "year_made",
            "latitude",
            "longitude",
            "location_precision",
            "region_name",
        ]
        labels = {
            "maker_name": "Maker (optional)",
            "how_made": "How it was made",
            "culture": "Culture / community",
            "year_made": "Year made (approximate)",
            "latitude": "Location",
            "longitude": "Location",
            "location_precision": "Show on the map",
            "region_name": "Region or city",
        }
        help_texts = {
            "maker_name": "The person who made it, if known. They don't need an account.",
            "technique": 'The main technique, e.g. "weaving".',
            "tools": 'Comma separated, e.g. "hand loom, wooden comb".',
            "size": 'e.g. "30 x 40 cm".',
            "region_name": 'Needed for "region or city only", e.g. "Oaxaca, Mexico".',
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "how_made": forms.Textarea(attrs={"rows": 4}),
            "culture": forms.Textarea(attrs={"rows": 3}),
            "materials": forms.CheckboxSelectMultiple,
            "latitude": forms.HiddenInput,
            "longitude": forms.HiddenInput,
            "location_precision": forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        approved = Q(status=Category.Status.APPROVED)
        if self.instance.category_id:
            approved |= Q(pk=self.instance.category_id)
        self.fields["category"].queryset = Category.objects.filter(approved)
        self.fields["materials"].queryset = Material.objects.all()
        self.fields["latitude"].required = False
        self.fields["longitude"].required = False

    def clean_year_made(self):
        year = self.cleaned_data.get("year_made")
        if year is not None and year > timezone.now().year:
            raise forms.ValidationError("The year made can't be in the future.")
        return year

    def clean(self):
        cleaned_data = super().clean()
        if "latitude" in self.errors or "longitude" in self.errors:
            return cleaned_data
        if cleaned_data.get("latitude") is None or cleaned_data.get("longitude") is None:
            self.add_error("latitude", "Choose the location on the map.")
        precision = cleaned_data.get("location_precision")
        if precision == Craft.LocationPrecision.REGION and not cleaned_data.get("region_name", "").strip():
            self.add_error("region_name", 'Enter the region or city for "region or city only".')
        return cleaned_data


def resize_photo(upload):
    upload.seek(0)
    with Image.open(upload) as original:
        image = ImageOps.exif_transpose(original)
        if image.mode in ("RGBA", "LA", "P"):
            image = image.convert("RGBA")
            background = Image.new("RGB", image.size, "white")
            background.paste(image, mask=image.getchannel("A"))
            image = background
        else:
            image = image.convert("RGB")
        image.thumbnail((MAX_PHOTO_SIDE, MAX_PHOTO_SIDE))
        output = BytesIO()
        image.save(output, format="JPEG", quality=85)
    return ContentFile(output.getvalue(), name=f"{Path(upload.name).stem}.jpg")


class PhotoForm(forms.ModelForm):
    class Meta:
        model = Photo
        fields = ["image", "alt_text", "caption"]
        labels = {
            "image": "Photo",
            "alt_text": "Alt text",
            "caption": "Caption (optional)",
        }
        help_texts = {
            "image": "JPG or PNG, at most 5 MB.",
            "alt_text": "What the photo shows, for people who can't see it.",
        }
        widgets = {
            "image": forms.FileInput(attrs={"accept": "image/jpeg,image/png"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            del self.fields["image"]
        self.fields["alt_text"].required = True

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if not image:
            return image
        if image.size > MAX_PHOTO_SIZE:
            raise forms.ValidationError("Photos can be at most 5 MB.")
        if image.image.format not in PHOTO_FORMATS:
            raise forms.ValidationError("Only JPG and PNG photos are allowed.")
        return resize_photo(image)


class BasePhotoFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        kept = 0
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE"):
                continue
            if form.instance.pk or data.get("image"):
                kept += 1
        if kept == 0:
            raise forms.ValidationError("Add at least one photo.")


PhotoFormSet = inlineformset_factory(
    Craft,
    Photo,
    form=PhotoForm,
    formset=BasePhotoFormSet,
    extra=3,
    max_num=MAX_PHOTOS,
    validate_max=True,
    can_delete=True,
    can_delete_extra=False,
)
