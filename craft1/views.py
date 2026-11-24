from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from .filters import CraftFilterForm, filter_crafts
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
