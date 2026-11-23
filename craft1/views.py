from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from .models import Craft, CraftStory


def home(request):
    return render(request, 'craft1/home.html')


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
    crafts = (
        Craft.objects.visible_to(request.user)
        .select_related("category")
        .prefetch_related("photos")
    )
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
