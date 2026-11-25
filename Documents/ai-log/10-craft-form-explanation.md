# AI output 10: add, edit and delete a craft, basic (#25)

The AI assistant's explanations and code snippets for #25, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 10.

# Part 1: what the issue needs

## 1. One form for add and edit

A `ModelForm` on `Craft` does most of the work: it builds the fields from the model, validates them (including the model's validators and constraints, NFR-05) and saves. The same form is used for editing by passing `instance=craft`. The view decides only two things: who may open it, and who the author is (the logged-in user on add, unchanged on edit).

Leave out of `fields` everything the user must not set: `author`, `is_hidden`, `hidden_reason`, timestamps. A field that isn't in `fields` can't be changed by a posted value, even if someone adds it to the request by hand. Leave out what #26 adds as well (colours, attributes).

The `__init__` is the place for choices that depend on the data:

- categories: approved ones, plus the craft's current category on edit (so a craft whose category is still pending can be edited without losing it, which matters once #26 adds suggestions)
- materials: the existing ones; adding new materials comes in #26

## 2. Extra validation

What the model can't know:

- **year made** not in the future, in `clean_year_made()`
- **region name** required when "region only" is chosen, in `clean()`, since it depends on two fields
- **location**: see below

Validation on the server is the real check. The browser's `required` attributes are just a convenience and can be skipped.

## 3. Picking the location (FR-14)

The model stores `latitude` and `longitude`. On the form they are **hidden inputs**, and a Leaflet map fills them in:

1. `map.on("click", ...)` gives the clicked `latlng`
2. put a marker there (or move the existing one) and write the values into the hidden inputs, rounded to 6 decimals like the model
3. make the marker `draggable` and update the inputs on `dragend`
4. on edit, or after a form error, the inputs already have values: start the map there and place the marker

Two details:

- after panning around the world, Leaflet can report a longitude of 200 or -190. `latlng.wrap()` brings it back into -180..180
- an error on a hidden field isn't shown by the usual field rendering. Make the fields `required=False`, check them yourself in `clean()` and put one clear error ("Choose the location on the map.") on `latitude`. Show it under the map in the template

**Without a mouse:** a Leaflet map can be focused with Tab, moved with the arrow keys and zoomed with + and -. Clicking is the missing piece, so add a "Use the map centre" button that puts the pin at `map.getCenter()`. Say so in a help text under the map, and announce the chosen location in an element with `role="status"`.

The exact / region only choice goes right under the map (wireframe 3), as radio buttons.

## 4. Photos: a formset

Each photo needs its own alt text, so "one file input with `multiple`" doesn't fit. An **inline formset** (`inlineformset_factory(Craft, Photo, ...)`) gives one small form per photo, each with the image, alt text and caption:

- `extra=3`: three empty rows on the add page. Empty rows are skipped, they don't cause "required" errors
- `can_delete=True`: a "Delete" checkbox on existing photos (`can_delete_extra=False` keeps it off the empty rows)
- `max_num=10, validate_max=True`: a limit
- "at least one photo" goes in the formset's `clean()`: count the rows that aren't deleted and are either an existing photo or have a new file. That covers both "no photo on add" and "removed the last photo on edit"
- give it a `prefix` ("photos"), so the field names are `photos-0-image` and don't clash with the craft form

For existing photos, leave out the file field (remove it in `__init__` when `self.instance.pk` is set). Replacing a file would leave the old file behind; deleting the photo and adding a new one is simpler and the delete already cleans up the file.

The view validates both, **both** of them, then saves inside `transaction.atomic()`: first the craft, then `form.save_m2m()` for the materials, then the formset with `photos.instance = craft`. Call `is_valid()` on both before checking, otherwise `form.is_valid() and photos.is_valid()` skips the photo errors when the craft form already failed.

The form needs `enctype="multipart/form-data"` and the view passes `request.FILES`, or no file arrives.

After an error, the browser doesn't keep the chosen files (a page can't fill a file input, for security). So the user has to pick the photos again. That's normal; the help text can mention it.

## 5. Checking and resizing photos (NFR-07, Architecture)

`forms.ImageField` already checks that the upload is a real image (it opens it with Pillow) and attaches the Pillow image as `upload.image`. On top of that:

- **size**: `upload.size > 5 * 1024 * 1024` → error
- **type**: `upload.image.format` must be `"JPEG"` or `"PNG"`. Check the format Pillow found, not the file name or the browser's `content_type`, which are just what the client says
- **resize**: open it again, `ImageOps.exif_transpose()` (phone photos are often stored sideways with a rotation tag; without this they show up rotated once the tag is gone), convert to RGB, `thumbnail((1600, 1600))` (keeps the proportions and never enlarges), save as JPEG with quality about 85 into a `BytesIO`, and return a `ContentFile` named `something.jpg`

PNGs with transparency: converting straight to RGB turns transparent areas black. Paste them onto a white background first.

Doing this in `clean_image()` means the resized file is what gets saved, through the normal storage, so it still works with the database storage in #30.

Also add `accept="image/jpeg,image/png"` to the file input. It only filters the file picker; the server check is what counts.

## 6. Owner only (FR-13)

One helper for edit and delete, as in the architecture doc:

```python
def get_own_craft_or_403(request, pk):
    craft = get_object_or_404(Craft.objects.visible_to(request.user), pk=pk)
    if craft.author_id is None or craft.author_id != request.user.id:
        raise PermissionDenied
    return craft
```

- `PermissionDenied` becomes a 403 page
- start from `visible_to()`, so a hidden craft of someone else gives 404 instead of telling them it exists
- a craft whose author was deleted (`None`) can't be edited on the site; staff use the admin
- the views also have `@login_required`, so a visitor is sent to log in (and comes back, UC-06 1a) instead of getting a 403

Hiding the Edit and Delete buttons for others is only for the looks. The check in the view is what protects the data.

## 7. Delete (UC-07)

- GET shows a confirmation page ("Delete ...? This can't be undone.") with a form
- only POST deletes. A link that deletes could be triggered by a crawler or another site
- `craft.delete()` deletes the photos too (CASCADE), and the existing `post_delete` signal on `Photo` deletes each file
- then a message and back to the home page

## 8. After saving

`redirect(craft)` uses `get_absolute_url()` to go to the craft page (US-08). Add a message: "added" or "changes saved".

## 9. Accessibility

- every field has a label; the photo rows are `fieldset`s with a legend ("Photo 1")
- the error summary from #24 also lists the photo errors, with links to the fields
- the location: the help text, the "Use the map centre" button and the `role="status"` message
- the alt text help explains what to write ("What the photo shows, for people who can't see it")

## 10. Tests

Upload tests need real small images: make one with Pillow into a `BytesIO` and wrap it in `SimpleUploadedFile`. Use a temporary `MEDIA_ROOT` (`override_settings` + `tempfile.mkdtemp()`, removed in `tearDownClass`), so tests don't fill your `media/` folder. To test the 5 MB limit without a 5 MB file, `unittest.mock.patch` the limit to a few bytes.

A formset post needs the management form fields: `photos-TOTAL_FORMS`, `photos-INITIAL_FORMS`, `photos-MIN_NUM_FORMS`, `photos-MAX_NUM_FORMS`, and for existing photos `photos-0-id`.

Worth testing: add with the user as author and the redirect; resized to 1600 and JPEG; a small photo not enlarged; required fields, no location, out-of-range location, no photo, no alt text, gif, not an image, too big; region needs a name and hides the exact location; future year; pending category not offered; edit filled in, saved, author unchanged; 403 for others, staff and a deleted author's craft; login redirect for visitors; last photo can't be removed; removing a photo deletes its file; adding a photo on edit; delete asks first, deletes on POST with the files, 403 for others, 404 for someone else's hidden craft.

# Part 2: snippets while building

## 11. The form

```python
class CraftForm(forms.ModelForm):
    class Meta:
        model = Craft
        fields = ["name", "description", "maker_name", "how_made", "technique", "tools",
                  "materials", "culture", "category", "country", "size", "year_made",
                  "latitude", "longitude", "location_precision", "region_name"]
        widgets = {
            "materials": forms.CheckboxSelectMultiple,
            "latitude": forms.HiddenInput,
            "longitude": forms.HiddenInput,
            "location_precision": forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        approved = Q(status=Category.Status.APPROVED)
        if self.instance.category_id:
            approved |= Q(pk=self.instance.category_id)
        self.fields["category"].queryset = Category.objects.filter(approved)
        self.fields["latitude"].required = False
        self.fields["longitude"].required = False

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("latitude") is None or cleaned_data.get("longitude") is None:
            self.add_error("latitude", "Choose the location on the map.")
        return cleaned_data
```

Skip the "choose the location" error when `latitude` or `longitude` already has an error of its own (e.g. out of range), so there aren't two messages for one problem.

## 12. Resizing

```python
def resize_photo(upload):
    upload.seek(0)
    with Image.open(upload) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
        image.thumbnail((1600, 1600))
        output = BytesIO()
        image.save(output, format="JPEG", quality=85)
    return ContentFile(output.getvalue(), name=f"{Path(upload.name).stem}.jpg")
```

The name only needs the right extension; `photo_upload_path()` gives the file its random name.

## 13. Photo form and formset

```python
class PhotoForm(forms.ModelForm):
    class Meta:
        model = Photo
        fields = ["image", "alt_text", "caption"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            del self.fields["image"]
        self.fields["alt_text"].required = True

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if not image:
            return image
        if image.size > MAX_PHOTO_SIZE:
            raise forms.ValidationError("Photos can be at most 5 MB.")
        if image.image.format not in {"JPEG", "PNG"}:
            raise forms.ValidationError("Only JPG and PNG photos are allowed.")
        return resize_photo(image)


class BasePhotoFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        kept = 0
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE"):
                continue
            if form.instance.pk or data.get("image"):
                kept += 1
        if kept == 0:
            raise forms.ValidationError("Add at least one photo.")


PhotoFormSet = inlineformset_factory(
    Craft, Photo, form=PhotoForm, formset=BasePhotoFormSet,
    extra=3, max_num=10, validate_max=True, can_delete=True, can_delete_extra=False,
)
```

## 14. The view, add and edit together

```python
def craft_form_page(request, craft=None):
    adding = craft is None
    form = CraftForm(request.POST or None, instance=craft)
    photos = PhotoFormSet(request.POST or None, request.FILES or None,
                          instance=craft or Craft(), prefix="photos")
    if request.method == "POST":
        form_valid = form.is_valid()
        photos_valid = photos.is_valid()
        if form_valid and photos_valid:
            with transaction.atomic():
                craft = form.save(commit=False)
                if adding:
                    craft.author = request.user
                craft.save()
                form.save_m2m()
                photos.instance = craft
                photos.save()
            return redirect(craft)
    return render(request, "craft1/craft_form.html", {"form": form, "photos": photos})
```

`instance=Craft()` on add: an unsaved craft, so the formset starts with no existing photos.

## 15. The location picker

```js
let marker = null;

function setLocation(latlng) {
    const point = latlng.wrap();
    latInput.value = point.lat.toFixed(6);
    lngInput.value = point.lng.toFixed(6);
    if (marker) {
        marker.setLatLng(latlng);
    } else {
        marker = L.marker(latlng, { draggable: true, title: "Craft location" }).addTo(map);
        marker.on("dragend", () => setLocation(marker.getLatLng()));
    }
    status.textContent = `Location set: ${latInput.value}, ${lngInput.value}`;
}

map.on("click", (event) => setLocation(event.latlng));
document.getElementById("use-centre").addEventListener("click", () => setLocation(map.getCenter()));

if (latInput.value && lngInput.value) {
    const start = L.latLng(parseFloat(latInput.value), parseFloat(lngInput.value));
    map.setView(start, 10);
    setLocation(start);
} else {
    map.setView([20, 0], 2);
}
```

## 16. A test image

```python
def make_image(name="photo.jpg", size=(120, 80), image_format="JPEG"):
    buffer = BytesIO()
    Image.new("RGB", size, "red").save(buffer, format=image_format)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=f"image/{image_format.lower()}")
```

Make a new one for every post: an uploaded file is read once and is empty the second time.

## 17. Error messages not showing: the browser stops the form first

The form fields have the `required` attribute (Django adds it for required fields), so when a required field is empty the browser blocks the submit itself and shows its own small bubble ("Please fill out this field") next to the first empty field, which disappears after a moment. The form never reaches the server, so the server's error messages and the error summary never appear. Only problems the browser doesn't know about (no location, no photo, a wrong file type picked with "All files") get through to the server.

Add `novalidate` to the form:

```html
<form method="post" enctype="multipart/form-data" novalidate>
```

The browser then always sends the form, and the server's checks, which run anyway, show all the errors at once, in the site's style, with the error summary and its focus. The `required` attributes stay in the HTML, so screen readers still announce the fields as required. Do the same on the register, login and delete account forms, which use the same error summary.
