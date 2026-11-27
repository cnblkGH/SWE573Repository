# AI output 13: reporting and moderation (#28)

The AI assistant's explanations and code snippets for #28, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 13.

# Part 1: what the issue needs

## 1. Two halves

- **On the site** (UC-08): a logged-in user reports a craft or a story with a reason and an optional comment. It's saved as an open report.
- **In the Django admin** (UC-09): staff see the reports, look at the item, and decide: hide it, delete it, or dismiss the reports. Whatever they decide closes **every** open report on that item.

The Report model, its "exactly one target" check and the "one open report per user per item" constraint are already there from #19. This issue is the forms, the views and the admin.

## 2. The report form

A `ModelForm` on `Report` with only `reason` and `comment`. The rest is set by the view: who reports (the logged-in user) and what is reported (the craft or the story). Never take those from the form; otherwise anyone could post a report in someone else's name, or about a different item than the page shows.

- reason: the four choices from the model as **radio buttons**. A ChoiceField built from the choices directly, so there's no "---------" option
- comment: optional, with a limit (1000 characters is plenty). The model's `TextField` has no limit, so the form needs one; reuse the field from #27 that counts line breaks once

Create the form with an instance that already has the reporter and the target: `ReportForm(data, instance=Report(reporter=user, craft=craft))`. `Report.clean()` checks that exactly one target is set, and it runs during form validation, so the target must be on the instance before `is_valid()`.

## 3. Who can report what

- logged in: `@login_required` (visitors go to log in and back)
- only what the user can see: load the craft with `Craft.objects.visible_to(user)`, and the story with `CraftStory.objects.visible_to(user)` **and** a visible craft. A story on a hidden craft shouldn't be reportable by people who can't see the craft. Otherwise 404
- not your own content: `PermissionDenied` (403). A craft whose author was deleted (`author_id` is `None`) can be reported by anyone
- the owner of a craft *can* report someone else's story on it

## 4. Reporting twice

The database already refuses a second open report by the same user on the same item. Don't let it get that far:

- check for an open report first, and if there is one, show "You already reported this craft. An admin will check it." instead of the form, on GET and on POST
- once an admin has closed the report (resolved or dismissed), the user can report again; that's what the constraint's condition allows
- two quick submits can still race past the check: catch the `IntegrityError` around `save()` (inside `transaction.atomic()`) and show the same message

After a report is saved: a message ("Thanks, an admin will check this.") and back to the craft page, or to the story on it.

The reporter's name isn't shown to the person who added the content; say so on the form, so people aren't afraid to report.

## 5. Links on the craft page

- the "Report" button in the craft's heading for logged-in users who aren't the owner
- a small "Report" link on every story the user didn't write. Several "Report" links on one page are ambiguous for screen readers, so add visually hidden text ("Report the story by ayse")

## 6. The admin: seeing the reports

The default changelist shows one row per report. UC-09 wants the admin to see everything about an item before deciding (2a). Without building a new page:

- order **open reports first**, then by item: annotate `open_first` (0 for open, 1 for the rest) and return it from `get_ordering()`. (`ordering = [...]` on the class can't refer to an annotation; the admin checks would complain)
- show **how many open reports** the same item has, with a `Subquery` that counts open reports with the same craft (or story)
- link to the item in the admin, and on the change page also to the item on the site
- the reason, a shortened comment, the reporter and the date

A report is what a user said, so it shouldn't be edited afterwards: make every field read-only, and turn off "add" (reports only come from the site). Status changes go through the actions. Remove the bulk "delete selected" action, so closed reports stay as a history. (Don't turn off delete permission completely: the admin then refuses to delete a craft or a user that has reports, because deleting them would cascade to reports it isn't allowed to delete.)

## 7. The admin actions

Three actions on selected reports. Each works on the **items** the selected reports are about, without duplicates (two reports on the same craft → one craft):

- **hide**: an intermediate page asks for the reason the owner will see (the hidden banner from #21 shows it). Then `is_hidden = True`, the reason, and all open reports on the item become **resolved** with `resolved_at`
- **delete**: an intermediate "This can't be undone" page, then delete the item. Its reports go with it (CASCADE from #19); a deleted story's craft stays
- **dismiss**: no change to the item, all its open reports become **dismissed**

Close the reports with one `update()` per item, and do it in the same transaction as the change to the item.

An intermediate page in an admin action works like this: the action returns a `TemplateResponse` with a form. The form posts back to the same changelist with `action`, the selected ids (`_selected_action`) and a marker like `apply`. Django calls the action again; this time it sees `apply`, does the work, and returns `None`, which sends the admin back to the list with the message.

Put the hide / unhide / delete / dismiss logic in small functions (`moderation/services.py`) instead of inside the admin class. Then the Craft and Story admin pages can use the same functions for their own "hide" and "unhide" actions, and they're easy to test.

The craft and story change pages also get their reports as a read-only inline, so an admin opening a craft sees why it was reported.

Only staff with permissions can use the admin (Django already checks); the actions require the "change" permission on reports.

## 8. Tests

Site: visitor to log in; form markup (radios, no blank choice, labels); saved as open with the right reporter and target; comment optional; reason required and limited to the four; comment too long; own craft or story 403; hidden craft, hidden story, story on a hidden craft 404; second open report refused on GET and POST; reporting again after it was closed; craft and story reports are separate; the report links for others, owner, visitor.

Admin (log in a superuser in the test): non-staff sent to the admin login; the list with the item link and open counts; open first; read-only; no add; no bulk delete; hide asks for a reason, then hides and resolves every open report on the item but not on others; hiding needs a reason; the hidden craft disappears for visitors and the owner sees the reason; hiding a story; dismiss; delete asks first, then deletes; deleting a story keeps the craft; hide / unhide from the craft and story admin; the reports inline.

To run an admin action in a test, post to the changelist: `{"action": "hide_items", "_selected_action": [pk], "apply": "Hide", "reason": "..."}`.

# Part 2: snippets while building

## 9. The report view

```python
def report_page(request, target, kind, back_url):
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
    return render(request, "moderation/report_form.html", {...})
```

`kind` is `"craft"` or `"story"`, so `**{kind: target}` is `craft=craft` or `story=story`.

## 10. Closing all open reports on an item

```python
def close_open_reports(target, status):
    return reports_on(target).filter(status=Report.Status.OPEN).update(
        status=status, resolved_at=timezone.now()
    )


@transaction.atomic
def hide(target, reason):
    target.is_hidden = True
    target.hidden_reason = reason
    target.save(update_fields=["is_hidden", "hidden_reason"])
    close_open_reports(target, Report.Status.RESOLVED)
```

## 11. Counting open reports on the same item

```python
same = Report.objects.filter(status=Report.Status.OPEN).filter(
    Q(craft__isnull=False, craft=OuterRef("craft"))
    | Q(story__isnull=False, story=OuterRef("story"))
)
count = same.order_by().values("status").annotate(total=Count("pk")).values("total")[:1]
Coalesce(Subquery(count, output_field=IntegerField()), Value(0))
```

`order_by()` removes the model's default ordering, which would otherwise be added to the GROUP BY and split the count.

## 12. An action with an intermediate page

```python
def hide_targets(modeladmin, request, queryset, targets, action):
    if "apply" in request.POST:
        form = HideForm(request.POST)
        if form.is_valid():
            for target in targets:
                services.hide(target, form.cleaned_data["reason"])
            modeladmin.message_user(request, f"{len(targets)} hidden.", messages.SUCCESS)
            return None
    else:
        form = HideForm()
    return TemplateResponse(request, "admin/moderation/confirm_action.html", {
        **modeladmin.admin_site.each_context(request),
        "form": form,
        "queryset": queryset,
        "action": action,
        "action_checkbox_name": helpers.ACTION_CHECKBOX_NAME,
        ...
    })
```

```html
<form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    {% for obj in queryset %}
        <input type="hidden" name="{{ action_checkbox_name }}" value="{{ obj.pk }}">
    {% endfor %}
    <input type="hidden" name="action" value="{{ action }}">
    <input type="submit" name="apply" value="Hide">
</form>
```

## 13. Open reports first

```python
def get_queryset(self, request):
    return super().get_queryset(request).annotate(
        open_first=Case(When(status=Report.Status.OPEN, then=Value(0)), default=Value(1)),
        open_count=open_reports_on_same_target(),
    )

def get_ordering(self, request):
    return ["open_first", "craft_id", "story_id", "-created_at"]
```

## 14. Correction: "Cannot resolve keyword 'open_first'"

Section 6 and snippet 13 were wrong. `ModelAdmin.get_queryset()` itself calls `get_ordering()` and applies it with `order_by()`, **before** the annotation is added in the subclass's `get_queryset()`. So `"open_first"` doesn't exist yet when Django tries to sort by it, and every admin page for reports fails with `FieldError`.

Don't sort by the annotation's name; return the expression itself from `get_ordering()`. Ordering accepts expressions, so it doesn't depend on an annotation at all:

```python
def get_ordering(self, request):
    open_first = Case(When(status=Report.Status.OPEN, then=Value(0)), default=Value(1))
    return [open_first.asc(), "craft_id", "story_id", "-created_at"]
```

Only `open_count` stays as an annotation in `get_queryset()`, because the list shows it.

## 15. Testing a message after a redirect

`assertRedirects()` also loads the page it redirects to, unless you pass `fetch_redirect_response=False`. That request shows the message and uses it up, so a later `self.client.get(...)` of the same page doesn't have it anymore. When the test checks the message on the next page, pass `fetch_redirect_response=False`.

