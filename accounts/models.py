from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    banned = models.BooleanField(default=False)
    ban_reason = models.TextField(blank=True)
    banned_at = models.DateTimeField(null=True, blank=True)
    banned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bans_given",
    )

    def __str__(self):
        return f"Profile of {self.user}"


class ModeratorMessage(models.Model):
    MAX_LENGTH = 2000

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="moderator_messages")
    text = models.TextField(max_length=MAX_LENGTH, validators=[MaxLengthValidator(MAX_LENGTH)])
    created_at = models.DateTimeField(auto_now_add=True)
    handled = models.BooleanField(default=False)

    class Meta:
        ordering = ["handled", "-created_at", "-id"]

    def __str__(self):
        return f"Message from {self.user}"
