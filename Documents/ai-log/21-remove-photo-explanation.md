# AI output 21: "Remove photo" in the craft form (#39)

The AI assistant's explanations and code snippets for #39, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 21.

# Part 1: what the issue needs

## 1. The problem

The add form has three photo rows. Once a file is chosen, browsers give no way to clear it, and alt text is required, so a row with a photo but no alt text (or alt text but no photo) fails with "This field is required". The only way out was reloading the page and losing everything typed. Saved photos on the edit page already have a checkbox; new rows (`can_delete_extra=False`) don't.

## 2. The fix needs no server change

An extra formset row that is completely empty isn't "changed", so Django skips it: no validation, nothing saved. So the button only has to make the row empty again:

- clear the file input (`input.value = ""` is allowed for clearing), the alt text and the caption
- then the server treats the row as untouched

Show the button only on rows without a saved photo, and only while something is in the row; hide it again after clearing, and move focus to the file field for keyboard users. Listen to both `input` and `change`: file inputs fire `change`. Run the check once on load too, because after a validation error the alt text comes back filled in.

## 3. The saved photos

Relabel their checkbox "Remove this photo" so both say the same thing. The `DELETE` field is added by the formset, so change its label in `add_fields()` of `BasePhotoFormSet`.

## 4. Tests

The script itself isn't run by Django's test client, so test what the server renders and does:

- every new row on the add page has the hidden button
- a saved photo has the checkbox and no button; the empty rows on the edit page have the button
- emptied rows are skipped and the craft is saved with the other photos

# Part 2: snippets

## The label

```python
def add_fields(self, form, index):
    super().add_fields(form, index)
    if "DELETE" in form.fields:
        form.fields["DELETE"].label = "Remove this photo"
```

## The script

```javascript
document.querySelectorAll(".photo-row").forEach((row) => {
    const button = row.querySelector(".remove-photo");
    if (!button) return;
    const fields = row.querySelectorAll("input:not([type=hidden]), textarea");
    const update = () => {
        button.hidden = !Array.from(fields).some((field) => field.value);
    };
    fields.forEach((field) => {
        field.addEventListener("input", update);
        field.addEventListener("change", update);
    });
    button.addEventListener("click", () => {
        fields.forEach((field) => {
            field.value = "";
        });
        update();
        row.querySelector("input[type=file]").focus();
    });
    update();
});
```
