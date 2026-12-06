from django.contrib.auth.models import User
from django.db.models import Q, Value
from django.db.models.functions import Concat

from .models import Craft, CraftStory
from .search import terms


def contributors(viewer):
    crafts = Craft.objects.visible_to(viewer)
    stories = CraftStory.objects.visible_to(viewer).filter(craft__in=crafts)
    return User.objects.filter(
        Q(pk__in=crafts.values("author")) | Q(pk__in=stories.values("author")),
        is_active=True,
    )


def search_people(viewer, text):
    words = terms(text)
    if not words:
        return User.objects.none()
    people = contributors(viewer).annotate(
        people_text=Concat("first_name", Value(" "), "last_name", Value(" "), "username")
    )
    for word in words:
        people = people.filter(people_text__unaccent__icontains=word)
    return people.order_by("first_name", "last_name", "username")
