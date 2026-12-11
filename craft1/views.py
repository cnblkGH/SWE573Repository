from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.utils import timezone
from django.db.models import Count, OuterRef, Prefetch, Q, Subquery
from django.http import Http404, JsonResponse, QueryDict
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .filters import CraftFilterForm, filter_crafts
from .forms import (
    AttributeFormSet,
    CollectionForm,
    CommentForm,
    CraftForm,
    MeasurementFormSet,
    PartFormSet,
    PhotoFormSet,
    SaveToCollectionForm,
    SourceFormSet,
    StoryForm,
    attribute_rows,
)
from . import activity
from .feed import PAGE_SIZE, feed_rows, load_items
from .models import Appreciation, Collection, CollectionItem, Comment, Craft, CraftFollow, CraftPart, CraftStory, Follow, Material, Technique, Tool
from .people import search_people
from .related import related_crafts
from .search import SEARCH_PREFETCH, matched_in


def wants_json(request):
    return request.get_preferred_type(["text/html", "application/json"]) == "application/json"


def api_response(data, status=200):
    return JsonResponse(data, status=status, json_dumps_params={"indent": 2, "ensure_ascii": False})


def craft_json(craft):
    return {"id": craft.pk, "name": craft.name, "url": craft.get_absolute_url()}


def person_json(user):
    return {"username": user.username, "name": user.get_full_name() or user.username, "url": reverse("profile", args=[user.username])}


def errors_json(form):
    return api_response({"errors": {field: list(errors) for field, errors in form.errors.items()}}, status=400)


def login_required_or_json(view):
    page_view = login_required(view)

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated and wants_json(request):
            return api_response({"error": "Log in to do this."}, status=403)
        return page_view(request, *args, **kwargs)

    return wrapper


def appreciation_json(request, craft):
    return api_response({
        "craft": craft_json(craft),
        "appreciated": Appreciation.objects.filter(user=request.user, craft=craft).exists(),
        "appreciations": craft.appreciations.count(),
    })


def filtered_crafts(request):
    visible = Craft.objects.visible_to(request.user)
    form = CraftFilterForm(request.GET or None, crafts=visible)
    return form, filter_crafts(visible, form)


def without_area(request):
    return querystring_without_page(request, "page", "bbox")


def querystring_without_page(request, *names):
    params = request.GET.copy()
    for name in names or ("page",):
        params.pop(name, None)
    return params.urlencode()


def tab_query(query, tab=None):
    params = QueryDict(mutable=True)
    params["q"] = query
    if tab:
        params["tab"] = tab
    return params.urlencode()


INTRO_COOKIE = "intro_hidden"


def home(request):
    form, _ = filtered_crafts(request)
    totals = Craft.objects.filter(is_hidden=False).aggregate(
        crafts=Count("pk"),
        countries=Count("country", distinct=True),
        contributors=Count("author", distinct=True),
    )
    return render(request, "craft1/home.html", {
        "form": form,
        "without_area": without_area(request),
        "querystring": querystring_without_page(request),
        "totals": totals,
        "intro_cookie": INTRO_COOKIE,
        "intro_hidden": request.COOKIES.get(INTRO_COOKIE) == "1",
    })


def craft_list(request):
    form, crafts = filtered_crafts(request)
    crafts = crafts.select_related("category").prefetch_related("photos")
    query = form.cleaned_data.get("q", "") if form.is_bound and form.is_valid() else ""
    tab = "people" if query and request.GET.get("tab") == "people" else "crafts"
    people = search_people(request.user, query) if query else None
    context = {
        "form": form,
        "without_area": without_area(request),
        "query": query,
        "tab": tab,
        "querystring": querystring_without_page(request),
        "crafts_tab_query": querystring_without_page(request, "page", "tab"),
        "people_tab_query": tab_query(query, "people"),
    }
    if tab == "people":
        page_obj = Paginator(people, 20).get_page(request.GET.get("page"))
        context["people_count"] = page_obj.paginator.count
        context["craft_count"] = crafts.count()
    else:
        if query:
            crafts = crafts.select_related("author").prefetch_related(*SEARCH_PREFETCH)
        page_obj = Paginator(crafts.with_appreciations(), 12).get_page(request.GET.get("page"))
        for craft in page_obj:
            craft.matched_in = matched_in(craft, query) if query else []
        context["craft_count"] = page_obj.paginator.count
        context["people_count"] = people.count() if query else 0
    context["page_obj"] = page_obj
    return render(request, "craft1/craft_list.html", context)


def profile(request, username):
    person = get_object_or_404(User, username=username, is_active=True)
    is_owner = request.user.is_authenticated and request.user.pk == person.pk
    visible = Craft.objects.visible_to(request.user)
    crafts = visible.filter(author=person).select_related("category").prefetch_related("photos").with_appreciations()
    stories = (
        CraftStory.objects.visible_to(request.user)
        .filter(author=person, craft__in=visible)
        .select_related("craft")
        .order_by("-created_at", "-id")
    )
    follows = request.user.is_authenticated and not is_owner and Follow.objects.filter(
        follower=request.user, followed=person
    ).exists()
    activities = None
    if is_owner:
        activities = Paginator(person.activities.all(), 20).get_page(request.GET.get("activity_page"))
        for item in activities:
            item.is_new = not item.read
        person.activities.filter(read=False).update(read=True)
    return render(request, "craft1/profile.html", {
        "activities": activities,
        "activity_query": querystring_without_page(request, "activity_page"),
        "person": person,
        "is_owner": is_owner,
        "follows": follows,
        "follower_count": person.follower_links.count(),
        "following_count": person.following_links.count(),
        "crafts": Paginator(crafts, 12).get_page(request.GET.get("page")),
        "stories": Paginator(stories, 10).get_page(request.GET.get("stories_page")),
        "crafts_query": querystring_without_page(request, "page"),
        "stories_query": querystring_without_page(request, "stories_page"),
        "collections": visible_collections(request.user, person),
    })


def visible_collections(viewer, owner):
    collections = Collection.objects.filter(owner=owner).annotate(
        craft_total=Count("items", filter=Q(items__craft__is_hidden=False))
    )
    if not (viewer.is_authenticated and viewer.pk == owner.pk):
        collections = collections.filter(public=True)
    return collections


def craft_detail(request, pk):
    return craft_page(request, pk)


def craft_page(request, pk, comment_form=None, status=200):
    crafts = (
        Craft.objects.visible_to(request.user)
        .select_related("category", "author")
        .prefetch_related(
            "photos",
            "materials__parent",
            "parts__materials__parent",
            "techniques",
            "tools",
            "colors",
            "sources",
            "measurements",
            Prefetch(
                "stories",
                queryset=CraftStory.objects.visible_to(request.user).select_related("author"),
                to_attr="visible_stories",
            ),
            Prefetch(
                "comments",
                queryset=Comment.objects.visible_to(request.user).select_related("author"),
                to_attr="visible_comments",
            ),
        )
    )
    craft = get_object_or_404(crafts, pk=pk)
    photos = list(craft.photos.all())
    is_owner = request.user.is_authenticated and craft.author_id == request.user.id
    own_story = next(
        (story for story in craft.visible_stories if story.author_id == request.user.id),
        None,
    )
    return render(request, "craft1/craft_detail.html", {
        "craft": craft,
        "measurements": sorted(craft.measurements.all(), key=lambda measurement: measurement.position),
        "location": craft.public_location(),
        "main_photo": photos[0] if photos else None,
        "photos": photos,
        "stories": craft.visible_stories,
        "own_story": own_story,
        "is_owner": is_owner,
        "comments": craft.visible_comments,
        **save_context(request, craft),
        "craft_follower_count": craft.follows.count(),
        "appreciation_count": craft.appreciations.count(),
        "related": related_crafts(craft, request.user),
        "appreciated": request.user.is_authenticated and not is_owner and craft.appreciations.filter(user=request.user).exists(),
        "follows_craft": request.user.is_authenticated and not is_owner and craft.follows.filter(user=request.user).exists(),
        "comment_form": comment_form or CommentForm(),
    }, status=status)


def save_context(request, craft, form=None):
    if not request.user.is_authenticated:
        return {}
    form = form or SaveToCollectionForm(owner=request.user)
    return {
        "save_form": form,
        "has_collections": form.fields["collection"].queryset.exists(),
        "saved_in": list(Collection.objects.filter(owner=request.user, crafts=craft)),
    }


@login_required_or_json
@require_POST
def save_to_collection(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    form = SaveToCollectionForm(request.POST, owner=request.user)
    if not form.is_valid():
        if wants_json(request):
            return errors_json(form)
        messages.error(request, " ".join(form.non_field_errors()) or "Check the collection name.")
        return redirect(f"{craft.get_absolute_url()}#save")
    collection, created = form.target()
    _, added = CollectionItem.objects.get_or_create(collection=collection, craft=craft)
    if wants_json(request):
        items = (
            collection.items.filter(craft__in=Craft.objects.visible_to(request.user))
            .select_related("craft")
            .order_by("-added_at", "-pk")
        )
        return api_response({
            "craft": craft_json(craft),
            "added": added,
            "collection": {
                "id": collection.pk,
                "name": collection.name,
                "public": collection.public,
                "created": created,
                "url": collection.get_absolute_url(),
                "crafts": [craft_json(item.craft) for item in items],
            },
        }, status=201 if added else 200)
    if added:
        messages.success(request, f'Saved to "{collection.name}".')
    else:
        messages.info(request, f'"{craft.name}" is already in "{collection.name}".')
    return redirect(f"{craft.get_absolute_url()}#save")


def get_collection(request, pk, change=False):
    collection = get_object_or_404(Collection.objects.select_related("owner"), pk=pk)
    is_owner = request.user.is_authenticated and collection.owner_id == request.user.pk
    if not is_owner and not collection.public:
        raise Http404
    if change and not is_owner:
        raise PermissionDenied
    return collection, is_owner


def collection_detail(request, pk):
    collection, is_owner = get_collection(request, pk)
    added = CollectionItem.objects.filter(collection=collection, craft=OuterRef("pk")).values("added_at")[:1]
    crafts = (
        Craft.objects.visible_to(request.user)
        .filter(pk__in=collection.items.values("craft"))
        .select_related("category")
        .prefetch_related("photos")
        .with_appreciations()
        .annotate(added_at=Subquery(added))
        .order_by("-added_at", "-pk")
    )
    form = CollectionForm(instance=collection, owner=request.user) if is_owner else None
    return render(request, "craft1/collection_detail.html", {
        "collection": collection,
        "is_owner": is_owner,
        "crafts": Paginator(crafts, 12).get_page(request.GET.get("page")),
        "form": form,
    })


@login_required
@require_POST
def collection_edit(request, pk):
    collection, _ = get_collection(request, pk, change=True)
    form = CollectionForm(request.POST, instance=collection, owner=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, "The collection has been saved.")
    else:
        messages.error(request, " ".join(error for errors in form.errors.values() for error in errors))
    return redirect(collection)


@login_required
@require_POST
def collection_remove(request, pk, craft_pk):
    collection, _ = get_collection(request, pk, change=True)
    deleted, _ = CollectionItem.objects.filter(collection=collection, craft_id=craft_pk).delete()
    if deleted:
        messages.success(request, "Removed from the collection.")
    return redirect(collection)


@login_required
@require_http_methods(["GET", "POST"])
def collection_delete(request, pk):
    collection, _ = get_collection(request, pk, change=True)
    if request.method == "POST":
        name = collection.name
        collection.delete()
        messages.success(request, f'"{name}" has been deleted.')
        return redirect(f'{reverse("profile", args=[request.user.username])}#collections')
    return render(request, "craft1/collection_confirm_delete.html", {"collection": collection})


def changed_meaningfully(form, photos, parts):
    return bool(
        {"description", "materials"} & set(form.changed_data)
        or form.cleaned_data.get("new_materials")
        or photos.new_objects
        or photos.deleted_objects
        or parts.new_objects
        or parts.deleted_objects
        or parts.changed_objects
    )


@login_required
@require_POST
def craft_follow(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    if craft.author_id == request.user.id:
        messages.error(request, "You can't follow your own craft.")
    else:
        _, created = CraftFollow.objects.get_or_create(user=request.user, craft=craft)
        if created:
            activity.craft_followed(craft, request.user)
            messages.success(request, f'You now follow "{craft.name}". Its new stories, comments and changes appear in your feed.')
        else:
            messages.info(request, f'You already follow "{craft.name}".')
    return redirect(craft)


@login_required_or_json
@require_POST
def appreciate(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    if craft.author_id == request.user.id:
        if wants_json(request):
            return api_response({"error": "You can't appreciate your own craft."}, status=403)
        messages.error(request, "You can't appreciate your own craft.")
    else:
        _, created = Appreciation.objects.get_or_create(user=request.user, craft=craft)
        if created:
            activity.appreciated(craft, request.user)
    if wants_json(request):
        return appreciation_json(request, craft)
    return redirect(f"{craft.get_absolute_url()}#appreciate")


@login_required_or_json
@require_POST
def unappreciate(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    Appreciation.objects.filter(user=request.user, craft=craft).delete()
    if wants_json(request):
        return appreciation_json(request, craft)
    return redirect(f"{craft.get_absolute_url()}#appreciate")


@login_required
@require_POST
def craft_unfollow(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    deleted, _ = CraftFollow.objects.filter(user=request.user, craft=craft).delete()
    if deleted:
        messages.success(request, f'You no longer follow "{craft.name}".')
    return redirect(craft)


@login_required_or_json
@require_POST
def comment_add(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    form = CommentForm(request.POST)
    if not form.is_valid():
        if wants_json(request):
            return errors_json(form)
        return craft_page(request, pk, comment_form=form)
    comment = form.save(commit=False)
    comment.craft = craft
    comment.author = request.user
    comment.save()
    activity.commented(comment)
    if wants_json(request):
        return api_response({
            "comment": {
                "id": comment.pk,
                "url": comment.get_absolute_url(),
                "text": comment.text,
                "created_at": timezone.localtime(comment.created_at).isoformat(timespec="seconds"),
                "author": person_json(request.user),
            },
            "craft": craft_json(craft),
            "comments_on_craft": Comment.objects.visible_to(request.user).filter(craft=craft).count(),
        }, status=201)
    messages.success(request, "Your comment has been added.")
    return redirect(comment.get_absolute_url())


@login_required
@require_http_methods(["GET", "POST"])
def comment_delete(request, pk):
    comments = Comment.objects.filter(author=request.user, craft__in=Craft.objects.visible_to(request.user))
    comment = get_object_or_404(comments.select_related("craft"), pk=pk)
    if request.method == "POST":
        craft = comment.craft
        comment.delete()
        messages.success(request, "Your comment has been deleted.")
        return redirect(f"{craft.get_absolute_url()}#comments")
    return render(request, "craft1/comment_confirm_delete.html", {"comment": comment, "craft": comment.craft})


def glossary(request):
    visible = Craft.objects.visible_to(request.user)
    visible_ids = visible.values("pk")
    crafts = Prefetch("crafts", queryset=visible.order_by("name", "pk").only("pk", "name"), to_attr="glossary_crafts")
    techniques = Technique.objects.filter(crafts__in=visible_ids).distinct().prefetch_related(crafts)
    tools = Tool.objects.filter(crafts__in=visible_ids).distinct().prefetch_related(crafts)
    used = Material.objects.filter(Q(crafts__in=visible_ids) | Q(craft_parts__craft__in=visible_ids)).values("pk")
    groups = Material.objects.filter(pk__in=used).values("parent")
    materials = (
        Material.objects.filter(Q(pk__in=used) | Q(pk__in=groups))
        .grouped()
        .select_related("parent")
        .prefetch_related(
            Prefetch("crafts", queryset=visible.only("pk", "name"), to_attr="direct_crafts"),
            Prefetch(
                "craft_parts",
                queryset=CraftPart.objects.filter(craft__in=visible_ids).select_related("craft"),
                to_attr="visible_parts",
            ),
            Prefetch("kinds", queryset=Material.objects.filter(pk__in=used).order_by("name"), to_attr="used_kinds"),
        )
    )
    materials = list(materials)
    for material in materials:
        by_pk = {craft.pk: craft for craft in material.direct_crafts}
        for part in material.visible_parts:
            by_pk.setdefault(part.craft_id, part.craft)
        material.glossary_crafts = sorted(by_pk.values(), key=lambda craft: (craft.name.lower(), craft.pk))
    return render(request, "craft1/glossary.html", {
        "sections": [
            ("techniques", "Techniques", "technique", list(techniques)),
            ("tools", "Tools", "tool", list(tools)),
            ("materials", "Materials", "material", materials),
        ],
    })


@login_required
@require_POST
def follow(request, username):
    person = get_object_or_404(User, username=username, is_active=True)
    if person.pk == request.user.pk:
        messages.error(request, "You can't follow yourself.")
    else:
        _, created = Follow.objects.get_or_create(follower=request.user, followed=person)
        name = person.get_full_name() or person.username
        if created:
            activity.followed(person, request.user)
            messages.success(request, f"You now follow {name}. Their new crafts and stories appear in your feed.")
        else:
            messages.info(request, f"You already follow {name}.")
    return redirect("profile", username=person.username)


@login_required
@require_POST
def unfollow(request, username):
    person = get_object_or_404(User, username=username)
    deleted, _ = Follow.objects.filter(follower=request.user, followed=person).delete()
    if deleted:
        messages.success(request, f"You no longer follow {person.get_full_name() or person.username}.")
    return redirect("profile", username=person.username)


@login_required
def feed(request):
    page_obj = Paginator(feed_rows(request.user), PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "craft1/feed.html", {
        "page_obj": page_obj,
        "items": load_items(page_obj.object_list),
        "following_count": request.user.following_links.count(),
        "craft_count": request.user.craft_follows.count(),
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
    data = request.POST or None
    parent = craft or Craft()
    form = CraftForm(data, instance=craft, user=request.user)
    photos = PhotoFormSet(data, request.FILES or None, instance=parent, prefix="photos")
    parts = PartFormSet(
        data,
        instance=parent,
        prefix="parts",
        queryset=CraftPart.objects.prefetch_related("materials"),
    )
    sources = SourceFormSet(data, instance=parent, prefix="sources")
    measurements = MeasurementFormSet(data, instance=parent, prefix="measurements")
    attributes = AttributeFormSet(data, initial=attribute_rows(craft), prefix="attributes")
    formsets = [("Photo", photos), ("Measurement", measurements), ("Part", parts), ("Detail", attributes), ("Source", sources)]
    formset_errors = False
    if request.method == "POST":
        valid = [form.is_valid()] + [formset.is_valid() for _, formset in formsets]
        formset_errors = not all(valid[1:])
        if all(valid):
            with transaction.atomic():
                craft = form.save(commit=False)
                if adding:
                    craft.author = request.user
                craft.attributes = attributes.as_dict()
                craft.save()
                form.save_m2m()
                for formset in (photos, measurements, parts, sources):
                    formset.instance = craft
                    formset.save()
                if not adding and changed_meaningfully(form, photos, parts):
                    craft.changed_at = timezone.now()
                    Craft.objects.filter(pk=craft.pk).update(changed_at=craft.changed_at)
            if adding:
                messages.success(request, f'"{craft.name}" has been added.')
            else:
                messages.success(request, "Your changes have been saved.")
            return redirect(craft)
    return render(request, "craft1/craft_form.html", {
        "form": form,
        "photos": photos,
        "parts": parts,
        "sources": sources,
        "attributes": attributes,
        "measurements": measurements,
        "formsets": formsets,
        "formset_errors": formset_errors,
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


@login_required
@require_http_methods(["GET", "POST"])
def story_edit(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    story = CraftStory.objects.filter(craft=craft, author=request.user).first()
    form = StoryForm(request.POST or None, instance=story)
    if request.method == "POST" and form.is_valid():
        story = form.save(commit=False)
        story.craft = craft
        story.author = request.user
        story.save()
        messages.success(request, "Your story has been saved.")
        return redirect(f"{craft.get_absolute_url()}#story-{story.pk}")
    return render(request, "craft1/story_form.html", {
        "form": form,
        "craft": craft,
        "story": story,
    })


@login_required
@require_http_methods(["GET", "POST"])
def story_delete(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    story = get_object_or_404(CraftStory, craft=craft, author=request.user)
    if request.method == "POST":
        story.delete()
        messages.success(request, "Your story has been deleted.")
        return redirect(f"{craft.get_absolute_url()}#stories")
    return render(request, "craft1/story_confirm_delete.html", {"craft": craft, "story": story})

