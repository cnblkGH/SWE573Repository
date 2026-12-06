from django import forms
from django.db.models import Q
from django_countries import countries

from .models import Category, Color, Material
from .search import search

OTHER_CATEGORY = "Other"


class MaterialChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        if obj.parent_id:
            return f"\u2003{obj.name}"
        return obj.name


class CraftFilterForm(forms.Form):
    q = forms.CharField(required=False, max_length=100, label="Search")
    country = forms.ChoiceField(required=False, label="Country")
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(), required=False, label="Category", empty_label="All categories"
    )
    material = MaterialChoiceField(
        queryset=Material.objects.none(), required=False, label="Material", empty_label="All materials"
    )
    color = forms.ModelChoiceField(
        queryset=Color.objects.none(), required=False, label="Colour", empty_label="All colours"
    )

    def __init__(self, *args, crafts, **kwargs):
        super().__init__(*args, **kwargs)
        codes = set(crafts.values_list("country", flat=True))
        self.fields["country"].choices = [("", "All countries")] + sorted(
            ((code, countries.name(code)) for code in codes), key=lambda choice: choice[1]
        )
        self.fields["category"].queryset = Category.objects.filter(status=Category.Status.APPROVED)
        used = Material.objects.filter(Q(crafts__in=crafts) | Q(craft_parts__craft__in=crafts)).values("pk")
        groups = Material.objects.filter(pk__in=used).values("parent")
        self.fields["material"].queryset = Material.objects.filter(Q(pk__in=used) | Q(pk__in=groups)).grouped()
        self.fields["color"].queryset = Color.objects.filter(crafts__in=crafts).distinct()
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["data-searchable"] = "true"

    @property
    def active(self):
        return self.is_bound and any(self.data.get(name) for name in self.fields)


def filter_crafts(crafts, form):
    if not form.is_bound:
        return crafts
    form.is_valid()
    data = form.cleaned_data
    if data.get("q"):
        crafts = search(crafts, data["q"])
    if data.get("country"):
        crafts = crafts.filter(country=data["country"])
    category = data.get("category")
    if category:
        if category.name == OTHER_CATEGORY:
            crafts = crafts.filter(Q(category=category) | Q(category__status=Category.Status.PENDING))
        else:
            crafts = crafts.filter(category=category)
    if data.get("material"):
        crafts = crafts.with_material(data["material"])
    if data.get("color"):
        crafts = crafts.filter(colors=data["color"])
    return crafts
