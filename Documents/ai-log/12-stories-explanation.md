# AI output 12: stories (#27)

The AI assistant's explanations and code snippets for #27, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 12.

# Part 1: what the issue needs

## 1. One story per user per craft, one page

The model from #19 already allows only one story per user per craft. The simplest way to match that in the views is to not have a "new story" page and an "edit story <id>" page, but **one** page per craft: `crafts/<id>/story/`.

- the view looks up the logged-in user's story for that craft
- found: the form edits it. Not found: the form makes a new one
- so the user can never end up trying to write a second story, and the unique constraint never has to show an error

Delete works the same way: `crafts/<id>/story/delete/` deletes **your** story on that craft.

## 2. Ownership without a check

Because both views only ever load `CraftStory.objects.filter(craft=craft, author=request.user)`, there's no URL that points at someone else's story. There's nothing to forbid: another user's story simply isn't found. That's safer than loading a story by its id and then checking the author, where forgetting the check would be a hole.

`craft` and `author` are not form fields; the view sets them. `is_hidden` and `hidden_reason` aren't form fields either, so an author editing a hidden story can't unhide it, and it stays hidden until an admin decides otherwise.

## 3. Only for crafts the user can see

Load the craft with `Craft.objects.visible_to(request.user)` and `get_object_or_404`. Someone else's hidden craft gives 404, so you can't write stories on it (and can't find out that it exists). The owner of a hidden craft still can, like everything else about their own craft.

`@login_required` sends visitors to log in and back to the story page.

## 4. The text

A `ModelForm` with only `text`:

- `required` plus the default stripping of `CharField` refuse an empty text and one with only spaces or line breaks
- the model's `max_length` gives the form field a 3000 limit and the textarea a `maxlength="3000"`

One catch with long texts: browsers send line breaks in a textarea as `\r\n` (two characters), but count them as **one** for `maxlength` and in JavaScript. So someone who typed exactly 3000 characters including line breaks would get "at most 3000 characters" from the server. Turn `\r\n` into `\n` before the length is checked, in the field's `to_python()`: a small `CharField` subclass, set with `field_classes` in the form's `Meta`. Then the browser, the counter and the server all count the same way, and the stored text has plain `\n` line breaks.

## 5. Showing stories safely

The craft page already shows `{{ story.text|linebreaksbr }}`. Django escapes the text first (autoescape), then turns line breaks into `<br>`. So `<script>` in a story is shown as text, and line breaks are kept. Never use `|safe` on user text.

## 6. The craft page

- the button in the Stories heading: "Write a story", or "Edit your story" if the user already has one. Visitors get "Log in to write a story", which goes to log in with `next` set to the story page
- the user's own story gets small Edit and Delete links. "Edit" alone is unclear for a screen reader user going through the links, so add visually hidden text: "Edit your story"
- each story gets an `id="story-<id>"`, and saving redirects to `craft-url#story-<id>`, so the page scrolls to the story that was just saved. After deleting, to `#stories`

Find the user's own story in the prefetched list (`craft.visible_stories`) instead of a new query, so the craft page's query count doesn't change.

## 7. The character counter

A counter under the textarea ("2754 characters left") helps, but done naively it's noisy: an `aria-live` region updated on every key press makes a screen reader interrupt the user all the time. Use two elements:

- a visible counter, updated on every `input` event, hidden from screen readers (`aria-hidden="true"`)
- a visually hidden `aria-live="polite"` element, updated only when the user stops typing for about a second

The help text says "Up to 3000 characters", so the form is still clear without JavaScript; `maxlength` stops typing past the limit, and the server checks it anyway.

## 8. Delete

Like the craft: a confirmation page on GET (with the start of the story, so it's clear which one), deletes on POST only. Reports about the story go with it (CASCADE from #19).

## 9. Tests

- visitor sent to log in (write and delete)
- the empty form for a new story: label, `maxlength`, counter, live region
- writing: saved with the right craft and author, redirect to the story's anchor, shown on the craft page with the name, message
- the second visit edits the same story, still one story
- empty, only spaces, 3001 characters refused; exactly 3000 fine; `\r\n` counted as one and stored as `\n`
- HTML escaped, line breaks as `<br>`
- someone else's story isn't shown in the form and isn't changed
- someone else's hidden craft: 404 on GET and POST
- a hidden story stays hidden after editing, and the form says so
- delete: GET asks, POST deletes with its reports, 404 without a story
- craft page links for a visitor, a user without a story, the author, and someone looking at another user's story

# Part 2: snippets while building

## 10. The views

```python
@login_required
@require_http_methods(["GET", "POST"])
def story_edit(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    story = CraftStory.objects.filter(craft=craft, author=request.user).first()
    form = StoryForm(request.POST or None, instance=story)
    if request.method == "POST" and form.is_valid():
        story = form.save(commit=False)
        story.craft = craft
        story.author = request.user
        story.save()
        messages.success(request, "Your story has been saved.")
        return redirect(f"{craft.get_absolute_url()}#story-{story.pk}")
    return render(request, "craft1/story_form.html", {"form": form, "craft": craft, "story": story})
```

`instance=None` makes a new story, `instance=story` edits it. Setting `craft` and `author` again on edit changes nothing, so the same code works for both.

## 11. Line breaks counted once

```python
class LongTextField(forms.CharField):
    def to_python(self, value):
        value = super().to_python(value)
        return value.replace("\r\n", "\n")


class StoryForm(forms.ModelForm):
    class Meta:
        model = CraftStory
        fields = ["text"]
        field_classes = {"text": LongTextField}
```

`to_python()` runs before the validators, so the 3000 limit is checked on the normalised text.

## 12. Own story from the prefetched list

```python
own_story = next(
    (story for story in craft.visible_stories if story.author_id == request.user.id),
    None,
)
```

## 13. The counter

```html
<p id="story-counter" class="form-text" aria-hidden="true"></p>
<p id="story-counter-status" class="visually-hidden" aria-live="polite"></p>
```

```js
const text = document.getElementById("id_text");
const max = parseInt(text.getAttribute("maxlength"), 10);
let timer = null;

function countMessage() {
    const left = max - text.value.length;
    return left === 1 ? "1 character left" : `${left} characters left`;
}

text.addEventListener("input", () => {
    counter.textContent = countMessage();
    clearTimeout(timer);
    timer = setTimeout(() => {
        counterStatus.textContent = countMessage();
    }, 1000);
});
```

Name the variable something other than `status`: `window.status` already exists in browsers.
