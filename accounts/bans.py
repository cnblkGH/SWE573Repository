from django.contrib.sessions.models import Session
from django.db import transaction
from django.utils import timezone

from .models import Profile

SESSION_KEY = "suspended_user"


def can_ban(user, staff):
    return not (user.is_staff or user.is_superuser or user.pk == staff.pk)


def active_ban(user):
    return Profile.objects.filter(user=user, banned=True).first()


def end_sessions(user):
    ended = 0
    for session in Session.objects.filter(expire_date__gt=timezone.now()):
        if session.get_decoded().get("_auth_user_id") == str(user.pk):
            session.delete()
            ended += 1
    return ended


@transaction.atomic
def ban(user, reason, by):
    Profile.objects.update_or_create(
        user=user,
        defaults={"banned": True, "ban_reason": reason, "banned_at": timezone.now(), "banned_by": by},
    )
    end_sessions(user)


def lift(user):
    return Profile.objects.filter(user=user, banned=True).update(
        banned=False, ban_reason="", banned_at=None, banned_by=None
    )
