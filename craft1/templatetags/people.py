from django import template

register = template.Library()


@register.filter
def display_name(user):
    if user is None:
        return "deleted user"
    return user.get_full_name() or user.username
