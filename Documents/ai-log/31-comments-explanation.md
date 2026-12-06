# AI output 31: comments (#49)

The AI assistant's explanations and code snippets for #49, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 31.

# Part 1: what the issue needs

## 1. Comments next to stories

Stories stay what a craft means to someone, one per user per craft. Comments are for short questions and additions ("Which loom was used?"), as many as people want, up to 1000 characters, shown oldest first under the stories. Logged-in users comment on crafts they can see; visitors get "Log in to comment". The author can delete their own comment after a confirmation page; others can report it.

## 2. Moderation

Comments are user content, so they work like stories: `is_hidden`, `hidden_reason` and `visible_to()`. A hidden comment is shown only to its author and staff, with the reason. The comment admin lists comments with their reports and can hide or show them again; hiding from the report list resolves the open reports, as for crafts and stories.

## 3. Reports with a third target

The report gets an optional `craft_comment` (named so because `comment` is already the reporter's note). The database rule becomes "exactly one of craft, story and comment", and `clean()` gives the same rule as a form error. One open report per user per comment, like the others. The report list, the link to the item in the admin and on the site, and the hide, delete and dismiss actions all handle comments.

## 4. Deleting

Comments are deleted with their craft and with their author's account (unlike crafts, which stay as "deleted user"); a comment's reports are deleted with it.

## 5. Errors

An empty or too long comment shows the craft page again with the error under the field and the text kept, so nothing typed is lost.

## 6. Tests

Adding, the author and date, empty and too long, visitors, hidden crafts, POST only; deleting own and not others', deletion with the craft and the account; hidden comments for the author, others and staff; reporting, one open report, not your own, exactly one target, hiding from the report list, the comment admin, reports deleted with the comment; the query count of the craft page.

# Part 2: snippets

## The three-target rule

```python
models.CheckConstraint(
    condition=(
        Q(craft__isnull=False, story__isnull=True, craft_comment__isnull=True)
        | Q(craft__isnull=True, story__isnull=False, craft_comment__isnull=True)
        | Q(craft__isnull=True, story__isnull=True, craft_comment__isnull=False)
    ),
    name="report_has_exactly_one_target",
)
```

## Adding a comment

```python
@login_required
@require_POST
def comment_add(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return craft_page(request, pk, comment_form=form)
    comment = form.save(commit=False)
    comment.craft = craft
    comment.author = request.user
    comment.save()
    return redirect(comment.get_absolute_url())
```

## The comments on the craft page

```python
Prefetch(
    "comments",
    queryset=Comment.objects.visible_to(request.user).select_related("author"),
    to_attr="visible_comments",
)
```
