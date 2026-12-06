from .models import Activity


def activity(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {"unread_activity": lambda: Activity.objects.filter(user=user, read=False).count()}
