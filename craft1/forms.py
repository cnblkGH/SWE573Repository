import json
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from django import forms
from django.core.files.base import ContentFile
from django.db.models import Q
from django.forms import BaseFormSet, BaseInlineFormSet, formset_factory, inlineformset_factory
from django.utils import timezone
from PIL import Image, ImageOps

from .models import (
    Category,
    Craft,
    CraftPart,
    CraftStory,
    Collection,
    Comment,
    Material,
    Measurement,
    Photo,
    Source,
    Technique,
    Tool,
    unit_error,
)
from .dates import century_of, century_years
from .units import LENGTH_UNITS, WEIGHT_UNITS, to_base, units_for

MAX_PHOTO_SIZE = 5 * 1024 * 1024
MAX_PHOTO_SIDE = 1600
MAX_PHOTOS = 10
PHOTO_FORMATS = {"JPEG", "PNG"}
MAX_PARTS = 20
MAX_SOURCES = 20
MATERIAL_NAME_LENGTH = Material._meta.get_field("name").max_length
TERM_NAME_LENGTH = Technique._meta.get_field("name").max_length


def parse_names(text, max_length=MATERIAL_NAME_LENGTH, kind="material"):
    names = []
    seen = set()
    for name in text.split(","):
        name = " ".join(name.split())
        if name and name.casefold() not in seen:
            seen.add(name.casefold())
            names.append(name)
    for name in names:
        if len(name) > max_length:
            raise forms.ValidationError(
                f'"{name[:20]}..." is too long, {kind} names can be at most {max_length} characters.'
            )
    return names


def parse_material_names(text):
    return parse_names(text)


def get_or_create_terms(model, names):
    terms = []
    for name in names:
        term = model.objects.filter(name__iexact=name).first()
        if term is None:
            term = model.objects.create(name=name)
        terms.append(term)
    return terms


def get_or_create_materials(names):
    return get_or_create_terms(Material, names)


def term_names(terms):
    return ", ".join(term.name for term in terms)


class TermNamesField(forms.CharField):
    def __init__(self, model, kind, **kwargs):
        self.model = model
        self.kind = kind
        kwargs.setdefault("required", False)
        kwargs.setdefault("max_length", 500)
        super().__init__(**kwargs)

    def clean(self, value):
        return parse_names(super().clean(value), TERM_NAME_LENGTH, self.kind)

    def suggest(self):
        self.widget.attrs["data-tags"] = "true"
        self.widget.attrs["data-options"] = json.dumps(list(self.model.objects.values_list("name", flat=True)))


class CraftForm(forms.ModelForm):
    class Meta:
        model = Craft
        fields = [
            "name",
            "description",
            "maker_name",
            "how_made",
            "materials",
            "colors",
            "culture",
            "category",
            "country",
            "size",
            "year_precision",
            "year_from",
            "year_to",
            "latitude",
            "longitude",
            "location_precision",
            "region_name",
        ]
        labels = {
            "maker_name": "Maker (optional)",
            "how_made": "How it was made",
            "culture": "Culture / community",
            "year_precision": "Date made",
            "year_from": "Year",
            "year_to": "To year",
            "size": "Size notes",
            "latitude": "Location",
            "longitude": "Location",
            "location_precision": "Show on the map",
            "region_name": "Region or city",
            "colors": "Colours",
        }
        help_texts = {
            "maker_name": "The person who made it, if known. They don't need an account.",
            "size": 'Anything the measurements don\'t cover, e.g. "measured with the doors open".',
            "region_name": 'Needed for "region or city only", e.g. "Oaxaca, Mexico".',
            "year_precision": "How exactly the date is known.",
            "year_from": 'For "exact" and "around", or the first year for "between".',
            "year_to": 'Only for "between".',
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "how_made": forms.Textarea(attrs={"rows": 4}),
            "culture": forms.Textarea(attrs={"rows": 3}),
            "materials": forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
            "colors": forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
            "latitude": forms.HiddenInput,
            "longitude": forms.HiddenInput,
            "location_precision": forms.RadioSelect,
        }

    technique_names = TermNamesField(
        Technique,
        "technique",
        label="Techniques",
        help_text='Pick from the suggestions or type a new one, comma separated, e.g. "backstrap weaving, brocade".',
    )
    tool_names = TermNamesField(
        Tool,
        "tool",
        label="Tools",
        help_text='Pick from the suggestions or type a new one, comma separated, e.g. "backstrap loom, pick".',
    )
    new_materials = forms.CharField(
        label="Other materials",
        required=False,
        max_length=300,
        help_text='Not in the list? Type them comma separated, e.g. "walnut, horn".',
    )
    new_category = forms.CharField(
        label="Or suggest a new category",
        required=False,
        max_length=Category._meta.get_field("name").max_length,
        help_text='If none of the categories fits. The craft shows under "Other" until an admin approves it.',
    )
    century = forms.IntegerField(
        label="Century",
        required=False,
        min_value=1,
        help_text="For example 19 for the 1800s.",
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.new_category_name = None
        if self.instance.year_precision == Craft.YearPrecision.CENTURY and self.instance.year_from:
            self.initial["century"] = century_of(self.instance.year_from)
        approved = Q(status=Category.Status.APPROVED)
        if self.instance.category_id:
            approved |= Q(pk=self.instance.category_id)
        self.fields["category"].queryset = Category.objects.filter(approved)
        self.fields["materials"].queryset = Material.objects.grouped()
        for name in ("technique_names", "tool_names"):
            self.fields[name].suggest()
        if self.instance.pk:
            self.initial["technique_names"] = term_names(self.instance.techniques.all())
            self.initial["tool_names"] = term_names(self.instance.tools.all())
        self.fields["materials"].required = False
        self.fields["category"].required = False
        self.fields["latitude"].required = False
        self.fields["longitude"].required = False

    def material_choices(self):
        tops = []
        kinds = {}
        for choice in self["materials"]:
            material = choice.data["value"].instance
            if material.parent_id:
                kinds.setdefault(material.parent_id, []).append(choice)
            else:
                tops.append((material.pk, choice))
        groups = [(choice, kinds[pk]) for pk, choice in tops if pk in kinds]
        single = [choice for pk, choice in tops if pk not in kinds]
        return {"single": single, "groups": groups}

    def apply_century(self, cleaned_data):
        if cleaned_data.get("year_precision") != Craft.YearPrecision.CENTURY:
            return
        century = cleaned_data.get("century")
        if century is None:
            if "century" not in self.errors:
                self.add_error("century", "Give the century.")
            return
        if century > century_of(timezone.now().year):
            self.add_error("century", "The date made can't be in the future.")
            return
        cleaned_data["year_from"], cleaned_data["year_to"] = century_years(century)

    def _post_clean(self):
        super()._post_clean()
        if "century" in self.errors and "year_from" in self.errors:
            del self.errors["year_from"]

    def clean_new_materials(self):
        return parse_material_names(self.cleaned_data.get("new_materials", ""))

    def clean(self):
        cleaned_data = super().clean()
        self.apply_century(cleaned_data)
        self.clean_category_choice(cleaned_data)
        if "materials" not in self.errors and "new_materials" not in self.errors:
            if not cleaned_data.get("materials") and not cleaned_data.get("new_materials"):
                self.add_error("materials", "Choose at least one material or type it under Other materials.")
        precision = cleaned_data.get("location_precision")
        if precision == Craft.LocationPrecision.REGION and not cleaned_data.get("region_name", "").strip():
            self.add_error("region_name", 'Enter the region or city for "region or city only".')
        if "latitude" not in self.errors and "longitude" not in self.errors:
            if cleaned_data.get("latitude") is None or cleaned_data.get("longitude") is None:
                self.add_error("latitude", "Choose the location on the map.")
        return cleaned_data

    def clean_category_choice(self, cleaned_data):
        if "category" in self.errors or "new_category" in self.errors:
            return
        category = cleaned_data.get("category")
        new_name = " ".join(cleaned_data.get("new_category", "").split())
        if category and new_name:
            self.add_error("new_category", "Choose a category from the list or suggest a new one, not both.")
        elif new_name:
            existing = Category.objects.filter(name__iexact=new_name).first()
            if existing is None:
                self.new_category_name = new_name
            elif existing.status == Category.Status.REJECTED:
                self.add_error(
                    "new_category",
                    "This category was suggested before and not accepted. Choose one from the list.",
                )
            else:
                cleaned_data["category"] = existing
        elif not category:
            self.add_error("category", "Choose a category or suggest a new one.")

    def save(self, commit=True):
        if self.new_category_name:
            self.instance.category = Category.objects.create(
                name=self.new_category_name,
                status=Category.Status.PENDING,
                suggested_by=self.user,
            )
        return super().save(commit)

    def _save_m2m(self):
        super()._save_m2m()
        self.instance.materials.add(*get_or_create_materials(self.cleaned_data["new_materials"]))
        self.instance.techniques.set(get_or_create_terms(Technique, self.cleaned_data["technique_names"]))
        self.instance.tools.set(get_or_create_terms(Tool, self.cleaned_data["tool_names"]))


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
    def add_fields(self, form, index):
        super().add_fields(form, index)
        if "DELETE" in form.fields:
            form.fields["DELETE"].label = "Remove this photo"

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


class PartForm(forms.ModelForm):
    material_names = forms.CharField(
        label="Materials",
        max_length=300,
        help_text='Comma separated, e.g. "walnut, brass".',
    )

    class Meta:
        model = CraftPart
        fields = ["name"]
        labels = {"name": "Part"}
        help_texts = {"name": 'e.g. "Handle".'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["material_names"] = ", ".join(
                material.name for material in self.instance.materials.all()
            )

    def clean_material_names(self):
        names = parse_material_names(self.cleaned_data["material_names"])
        if not names:
            raise forms.ValidationError("Add at least one material for this part.")
        return names

    def _save_m2m(self):
        super()._save_m2m()
        self.instance.materials.set(get_or_create_materials(self.cleaned_data["material_names"]))


class BasePartFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        seen = set()
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE") or not data.get("name"):
                continue
            name = data["name"].strip().casefold()
            if name in seen:
                raise forms.ValidationError("Each part name can only be used once.")
            seen.add(name)


PartFormSet = inlineformset_factory(
    Craft,
    CraftPart,
    form=PartForm,
    formset=BasePartFormSet,
    extra=1,
    max_num=MAX_PARTS,
    validate_max=True,
    can_delete=True,
    can_delete_extra=False,
)


class SourceForm(forms.ModelForm):
    class Meta:
        model = Source
        fields = ["url", "description"]
        labels = {"url": "Link", "description": "Description"}
        help_texts = {"description": "e.g. a book, a museum or the person who told you."}


SourceFormSet = inlineformset_factory(
    Craft,
    Source,
    form=SourceForm,
    extra=1,
    max_num=MAX_SOURCES,
    validate_max=True,
    can_delete=True,
    can_delete_extra=False,
)


class MeasurementForm(forms.ModelForm):
    amount = forms.DecimalField(label="Value", max_digits=10, decimal_places=2, min_value=Decimal("0.01"))

    class Meta:
        model = Measurement
        fields = ["kind", "amount", "unit", "approximate"]
        labels = {"kind": "Measurement", "unit": "Unit", "approximate": "Approximate"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["amount"] = self.instance.amount
        self.fields["unit"].choices = [
            ("", "---------"),
            ("Length", [(unit, unit) for unit in LENGTH_UNITS]),
            ("Weight", [(unit, unit) for unit in WEIGHT_UNITS]),
        ]

    def clean(self):
        cleaned_data = super().clean()
        kind = cleaned_data.get("kind")
        unit = cleaned_data.get("unit")
        if kind and unit and unit not in units_for(kind):
            self.add_error("unit", unit_error(kind))
        return cleaned_data

    def _post_clean(self):
        amount = self.cleaned_data.get("amount")
        unit = self.cleaned_data.get("unit")
        if amount is not None and unit:
            self.instance.value = to_base(amount, unit)
        super()._post_clean()


class BaseMeasurementFormSet(BaseInlineFormSet):
    def clean(self):
        seen = set()
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE") or not data.get("kind"):
                continue
            if data["kind"] in seen:
                label = dict(Measurement.Kind.choices)[data["kind"]]
                raise forms.ValidationError(f"Each measurement can only be given once ({label}).")
            seen.add(data["kind"])
        super().clean()


MeasurementFormSet = inlineformset_factory(
    Craft,
    Measurement,
    form=MeasurementForm,
    formset=BaseMeasurementFormSet,
    extra=1,
    max_num=len(Measurement.Kind.values),
    validate_max=True,
    can_delete=True,
    can_delete_extra=False,
)


class AttributeForm(forms.Form):
    name = forms.CharField(
        label="Name",
        required=False,
        max_length=Craft.MAX_ATTRIBUTE_NAME_LENGTH,
    )
    value = forms.CharField(
        label="Value",
        required=False,
        max_length=Craft.MAX_ATTRIBUTE_VALUE_LENGTH,
    )

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name", "")
        value = cleaned_data.get("value", "")
        if name and not value and "value" not in self.errors:
            self.add_error("value", "Enter a value for this detail.")
        if value and not name and "name" not in self.errors:
            self.add_error("name", "Enter a name for this detail.")
        return cleaned_data


class BaseAttributeFormSet(BaseFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        seen = set()
        for name, _ in self.rows():
            if name.casefold() in seen:
                raise forms.ValidationError(f'Each detail name can only be used once ("{name}").')
            seen.add(name.casefold())

    def rows(self):
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE") or not data.get("name"):
                continue
            yield data["name"], data["value"]

    def as_dict(self):
        return dict(self.rows())


AttributeFormSet = formset_factory(
    AttributeForm,
    formset=BaseAttributeFormSet,
    extra=1,
    max_num=Craft.MAX_ATTRIBUTES,
    validate_max=True,
    can_delete=True,
    can_delete_extra=False,
)


def attribute_rows(craft):
    if craft is None:
        return []
    return [{"name": name, "value": value} for name, value in craft.attributes.items()]


class LongTextField(forms.CharField):
    def to_python(self, value):
        value = super().to_python(value)
        return value.replace("\r\n", "\n")


class StoryForm(forms.ModelForm):
    class Meta:
        model = CraftStory
        fields = ["text"]
        field_classes = {"text": LongTextField}
        labels = {"text": "Your story"}
        help_texts = {
            "text": f"What this craft means to you, or what you know about it. Up to {CraftStory.MAX_LENGTH} characters.",
        }
        widgets = {"text": forms.Textarea(attrs={"rows": 8})}


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        field_classes = {"text": LongTextField}
        labels = {"text": "Your comment"}
        help_texts = {"text": f"A short question or addition, up to {Comment.MAX_LENGTH} characters."}
        widgets = {"text": forms.Textarea(attrs={"rows": 3})}


COLLECTION_NAME_LENGTH = Collection._meta.get_field("name").max_length


def collection_named(owner, name):
    return Collection.objects.filter(owner=owner, name__iexact=" ".join(name.split())).first()


class CollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ["name", "public"]
        labels = {"name": "Name", "public": "Public"}
        help_texts = {"public": "Public collections are shown on your profile. Private ones only to you."}

    def __init__(self, *args, owner, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        existing = collection_named(self.owner, name)
        if existing is not None and existing.pk != self.instance.pk:
            raise forms.ValidationError("You already have a collection with this name.")
        return name


class SaveToCollectionForm(forms.Form):
    collection = forms.ModelChoiceField(
        label="Save to",
        queryset=Collection.objects.none(),
        required=False,
        empty_label="Choose a collection",
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )
    new_name = forms.CharField(
        label="Or a new collection",
        max_length=COLLECTION_NAME_LENGTH,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": 'e.g. "Lesson: Türkiye"'}),
    )

    def __init__(self, *args, owner, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner
        self.fields["collection"].queryset = Collection.objects.filter(owner=owner)

    def clean(self):
        cleaned_data = super().clean()
        new_name = " ".join(cleaned_data.get("new_name", "").split())
        collection = cleaned_data.get("collection")
        if collection and new_name:
            raise forms.ValidationError("Choose a collection or type a new name, not both.")
        if not collection and not new_name:
            raise forms.ValidationError("Choose a collection or type a name for a new one.")
        cleaned_data["new_name"] = new_name
        return cleaned_data

    def target(self):
        if self.cleaned_data["collection"]:
            return self.cleaned_data["collection"], False
        name = self.cleaned_data["new_name"]
        existing = collection_named(self.owner, name)
        if existing is not None:
            return existing, False
        return Collection.objects.create(owner=self.owner, name=name), True


class MoveCraftsForm(forms.Form):
    category = forms.ModelChoiceField(
        label="Move their crafts to",
        queryset=Category.objects.filter(status=Category.Status.APPROVED),
    )


class MergeMaterialsForm(forms.Form):
    material = forms.ModelChoiceField(label="Keep this material", queryset=Material.objects.all())


def merge_form(model):
    label = model._meta.verbose_name

    class MergeForm(forms.Form):
        entry = forms.ModelChoiceField(label=f"Keep this {label}", queryset=model.objects.all())

    return MergeForm
