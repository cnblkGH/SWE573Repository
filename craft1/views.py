from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .filters import CraftFilterForm, filter_crafts
from .forms import CraftForm, PhotoFormSet
from .models import Craft, CraftStory


def filtered_crafts(request):
    visible = Craft.objects.visible_to(request.user)
    form = CraftFilterForm(request.GET or None, crafts=visible)
    return form, filter_crafts(visible, form)


def querystring_without_page(request):
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()


def home(request):
    form, _ = filtered_crafts(request)
    return render(request, "craft1/home.html", {
        "form": form,
        "querystring": querystring_without_page(request),
    })


def craft_list(request):
    form, crafts = filtered_crafts(request)
    crafts = crafts.select_related("category").prefetch_related("photos")
    paginator = Paginator(crafts, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "craft1/craft_list.html", {
        "form": form,
        "page_obj": page_obj,
        "querystring": querystring_without_page(request),
    })


def craft_detail(request, pk):
    crafts = (
        Craft.objects.visible_to(request.user)
        .select_related("category", "author")
        .prefetch_related(
            "photos",
            "materials",
            "parts__materials",
            "colors",
            "sources",
            Prefetch(
                "stories",
                queryset=CraftStory.objects.visible_to(request.user).select_related("author"),
                to_attr="visible_stories",
            ),
        )
    )
    craft = get_object_or_404(crafts, pk=pk)
    photos = list(craft.photos.all())
    is_owner = request.user.is_authenticated and craft.author_id == request.user.id
    return render(request, "craft1/craft_detail.html", {
        "craft": craft,
        "location": craft.public_location(),
        "main_photo": photos[0] if photos else None,
        "photos": photos,
        "stories": craft.visible_stories,
        "is_owner": is_owner,
    })


def craft_map_data(request):
    _, crafts = filtered_crafts(request)
    crafts = crafts.select_related("category").prefetch_related("photos")
    data = []
    for craft in crafts:
        photos = list(craft.photos.all())
        photo = photos[0] if photos else None
        data.append({
            "id": craft.pk,
            "name": craft.name,
            "url": craft.get_absolute_url(),
            "category": craft.category.name,
            "country": str(craft.country.name),
            "photo": photo.image.url if photo else None,
            "photo_alt": photo.alt_text if photo else "",
            "location": craft.public_location(),
        })
    return JsonResponse({"crafts": data})


def get_own_craft_or_403(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    if craft.author_id is None or craft.author_id != request.user.id:
        raise PermissionDenied
    return craft


def craft_form_page(request, craft=None):
    adding = craft is None
    form = CraftForm(request.POST or None, instance=craft)
    photos = PhotoFormSet(
        request.POST or None,
        request.FILES or None,
        instance=craft or Craft(),
        prefix="photos",
    )
    if request.method == "POST":
        form_valid = form.is_valid()
        photos_valid = photos.is_valid()
        if form_valid and photos_valid:
            with transaction.atomic():
                craft = form.save(commit=False)
                if adding:
                    craft.author = request.user
                craft.save()
                form.save_m2m()
                photos.instance = craft
                photos.save()
            if adding:
                messages.success(request, f'"{craft.name}" has been added.')
            else:
                messages.success(request, "Your changes have been saved.")
            return redirect(craft)
    return render(request, "craft1/craft_form.html", {
        "form": form,
        "photos": photos,
        "craft": None if adding else craft,
    })


@login_required
@require_http_methods(["GET", "POST"])
def craft_add(request):
    return craft_form_page(request)


@login_required
@require_http_methods(["GET", "POST"])
def craft_edit(request, pk):
    craft = get_own_craft_or_403(request, pk)
    return craft_form_page(request, craft)


@login_required
@require_http_methods(["GET", "POST"])
def craft_delete(request, pk):
    craft = get_own_craft_or_403(request, pk)
    if request.method == "POST":
        name = craft.name
        craft.delete()
        messages.success(request, f'"{name}" has been deleted.')
        return redirect("home")
    return render(request, "craft1/craft_confirm_delete.html", {"craft": craft})
