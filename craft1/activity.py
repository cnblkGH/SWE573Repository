from django.template.defaultfilters import truncatechars
from django.urls import reverse

from .models import Activity, Comment, Craft, CraftStory

EXCERPT = 80


def name(user):
    return user.get_full_name() or user.username


def record(user, kind, text, link, actor=None, reason=""):
    if user is None or (actor is not None and actor.pk == user.pk):
        return None
    return Activity.objects.create(
        user=user, kind=kind, text=truncatechars(text, Activity.MAX_TEXT), link=link, reason=reason
    )


def describe(target):
    if isinstance(target, Craft):
        return f'your craft "{target.name}"', target.get_absolute_url()
    if isinstance(target, CraftStory):
        return f'your story about "{target.craft.name}"', f"{target.craft.get_absolute_url()}#story-{target.pk}"
    if isinstance(target, Comment):
        return f'your comment on "{target.craft.name}"', target.get_absolute_url()
    raise TypeError(target)


def hidden(target, reason, actor=None):
    what, link = describe(target)
    return record(target.author, Activity.Kind.HIDDEN, f"An admin hid {what}.", link, actor, reason)


def shown(target, actor=None):
    what, link = describe(target)
    return record(target.author, Activity.Kind.SHOWN, f"An admin showed {what} again.", link, actor)


def commented(comment):
    text = f'{name(comment.author)} commented on "{comment.craft.name}": "{truncatechars(comment.text, EXCERPT)}"'
    return record(comment.craft.author, Activity.Kind.COMMENT, text, comment.get_absolute_url(), comment.author)


def appreciated(craft, user):
    text = f'{name(user)} appreciated "{craft.name}".'
    return record(craft.author, Activity.Kind.APPRECIATION, text, craft.get_absolute_url(), user)


def followed(person, user):
    text = f"{name(user)} started following you."
    return record(person, Activity.Kind.FOLLOW, text, reverse("profile", args=[user.username]), user)


def craft_followed(craft, user):
    text = f'{name(user)} started following "{craft.name}".'
    return record(craft.author, Activity.Kind.CRAFT_FOLLOW, text, craft.get_absolute_url(), user)
