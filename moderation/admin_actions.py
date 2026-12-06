from django.contrib import messages
from django.contrib.admin import helpers
from django.template.response import TemplateResponse

from . import services
from .forms import HideForm


def confirm_page(modeladmin, request, queryset, *, action, title, intro, targets, button, form=None, labels=None):
    return TemplateResponse(request, "admin/moderation/confirm_action.html", {
        **modeladmin.admin_site.each_context(request),
        "title": title,
        "intro": intro,
        "opts": modeladmin.model._meta,
        "queryset": queryset,
        "target_labels": labels if labels is not None else [services.label(target) for target in targets],
        "form": form,
        "action": action,
        "button": button,
        "action_checkbox_name": helpers.ACTION_CHECKBOX_NAME,
    })


def hide_targets(modeladmin, request, queryset, targets, action):
    if "apply" in request.POST:
        form = HideForm(request.POST)
        if form.is_valid():
            for target in targets:
                services.hide(target, form.cleaned_data["reason"], actor=request.user)
            modeladmin.message_user(
                request,
                f"{len(targets)} hidden. Their open reports are now resolved.",
                messages.SUCCESS,
            )
            return None
    else:
        form = HideForm()
    return confirm_page(
        modeladmin,
        request,
        queryset,
        action=action,
        title="Hide",
        intro="These will be hidden from everyone except their owner and staff. The owner sees the reason.",
        targets=targets,
        button="Hide",
        form=form,
    )


def unhide_targets(modeladmin, request, targets):
    for target in targets:
        services.unhide(target, actor=request.user)
    modeladmin.message_user(request, f"{len(targets)} shown again.", messages.SUCCESS)
