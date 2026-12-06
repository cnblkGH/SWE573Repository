from django import template
from django.urls import reverse
from django.utils.html import format_html

register = template.Library()


@register.filter
def display_name(user):
    if user is None:
        return "deleted user"
    return user.get_full_name() or user.username


@register.filter
def profile_link(user):
    if user is None:
        return "deleted user"
    return format_html('<a href="{}">{}</a>', reverse("profile", args=[user.username]), display_name(user))
