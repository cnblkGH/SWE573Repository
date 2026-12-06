from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from craft1.models import Comment, Craft, CraftStory

from .forms import ReportForm
from .models import Report


def report_page(request, target, kind, back_url, noun=None):
    if target.author_id == request.user.id:
        raise PermissionDenied
    already = Report.objects.filter(
        reporter=request.user, status=Report.Status.OPEN, **{kind: target}
    ).exists()
    report = Report(reporter=request.user, **{kind: target})
    form = ReportForm(request.POST or None, instance=report)
    if request.method == "POST" and not already and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            already = True
        else:
            messages.success(request, "Thanks, an admin will check this.")
            return redirect(back_url)
    return render(request, "moderation/report_form.html", {
        "form": form,
        "target": target,
        "kind": kind,
        "noun": noun or kind,
        "back_url": back_url,
        "already": already,
    })


@login_required
@require_http_methods(["GET", "POST"])
def report_craft(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    return report_page(request, craft, "craft", craft.get_absolute_url())


@login_required
@require_http_methods(["GET", "POST"])
def report_story(request, pk):
    stories = CraftStory.objects.visible_to(request.user).filter(
        craft__in=Craft.objects.visible_to(request.user)
    )
    story = get_object_or_404(stories.select_related("craft"), pk=pk)
    return report_page(request, story, "story", f"{story.craft.get_absolute_url()}#story-{story.pk}")


@login_required
@require_http_methods(["GET", "POST"])
def report_comment(request, pk):
    comments = Comment.objects.visible_to(request.user).filter(
        craft__in=Craft.objects.visible_to(request.user)
    )
    comment = get_object_or_404(comments.select_related("craft", "author"), pk=pk)
    return report_page(request, comment, "craft_comment", comment.get_absolute_url(), noun="comment")
