from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render

from .models import Craft, CraftStory


def home(request):
    return render(request, 'craft1/home.html')


def craft_detail(request, pk):
    # visible_to(): a hidden craft is a 404 for everyone except its owner and staff
    crafts = (
        Craft.objects.visible_to(request.user)
        .select_related("category", "author")
        .prefetch_related(
            "photos",
            "materials",
            "parts__materials",
            "colors",
            "sources",
            # stories have their own is_hidden, so they need the same visible_to() rule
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
        # the only location the page gets (NFR-06)
        "location": craft.public_location(),
        "main_photo": photos[0] if photos else None,
        "photos": photos,
        "stories": craft.visible_stories,
        "is_owner": is_owner,
    })
