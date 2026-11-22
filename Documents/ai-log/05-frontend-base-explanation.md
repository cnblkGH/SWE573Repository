# AI output 05: frontend base (#20)

The AI assistant's explanations and code snippets for #20, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 5.

## 1. The base template

A base template is the page skeleton every other template extends. It usually has three layers:

1. **The document head:** `<!DOCTYPE html>`, `<html lang="en">`, `<meta charset="utf-8">`, the viewport meta tag (`width=device-width, initial-scale=1`), the title, then the stylesheets: Bootstrap first, your own CSS after it so yours can override it.
2. **The page frame:** the header/navigation, a place for Django's messages ("Craft saved", "You already reported this craft"), the main content area and a footer.
3. **The end of the body:** Bootstrap's JavaScript bundle (needed for the menu button that collapses the navigation on phones), then page-specific scripts.

Blocks are the places a child template can fill or change. A typical set:

| Block | What a page puts there |
| --- | --- |
| `title` | the page's own title, e.g. the craft name |
| `extra_head` | CSS only this page needs (Leaflet's CSS on map pages) |
| `content` | the page itself |
| `extra_js` | scripts only this page needs (Leaflet, the map code) |

Keep the blocks few. Every block is a promise that pages may change that part.

Two things your current `home.html` doesn't have yet: the **viewport meta tag** (without it, phones show a shrunk desktop page, which breaks NFR-01) and **`lang="en"`** (screen readers use it to pick the pronunciation).

Since `accounts` and `moderation` pages will extend it too, it doesn't belong to one app. The usual place is a project-level `templates/` folder next to `manage.py`, added to `TEMPLATES["DIRS"]` in settings (`BASE_DIR / "templates"`). App templates stay in their apps and start with `{% extends "base.html" %}`.

## 2. Bootstrap from a CDN

The issue asks for Bootstrap from a CDN with integrity hashes. Bootstrap's own "Download" page lists the jsDelivr links: one CSS file and `bootstrap.bundle.min.js` (the bundle includes Popper, which the dropdowns and the collapsing menu need).

The `integrity` attribute is **Subresource Integrity**: a hash of the exact file. The browser downloads the file, hashes it, and refuses to use it if the hash doesn't match. So if the CDN were ever hacked or served a changed file, your site would refuse it instead of running someone else's code. It goes together with `crossorigin="anonymous"`.

Two practical points:
- **Pin the exact version** in the URL (e.g. `bootstrap@5.3.x` with the real number). A hash only matches one exact file.
- **Copy the links and hashes from getbootstrap.com**, not from me or a tutorial. I can't guarantee a hash from memory is right, and a wrong hash means the browser silently ignores the file. If the page suddenly looks unstyled, a wrong hash is the first thing to check (the browser console says so).

## 3. Theming Bootstrap with your own colours

To replace Bootstrap's blue with your brown: Bootstrap 5.3 uses CSS variables, so you can override many things in your own CSS without Sass. But there's a catch: **not everything follows `--bs-primary`**.

- Utilities like `bg-primary` and `text-primary` use `--bs-primary-rgb`, so setting `--bs-primary` and `--bs-primary-rgb` on `:root` changes them.
- Links use `--bs-link-color` and `--bs-link-color-rgb` (plus the hover versions).
- **Buttons don't.** `.btn-primary` has its own variables (`--bs-btn-bg`, `--bs-btn-border-color`, `--bs-btn-hover-bg`, ...) with the blue already filled in. You override those on `.btn-primary` in your CSS, or make your own class like `.btn-brand`.

So the recipe: define your palette once as your own variables (`--craft-brown: #...`), then point Bootstrap's variables at them. Every colour lives in one place, and the style guide can list exactly those variables.

For contrast (the issue asks for WCAG AA): normal text needs at least 4.5:1 against its background, large text 3:1. Check each pair you actually use, e.g. white text on the brown header and brown links on the page background. WebAIM's contrast checker is enough.

## 4. crispy-forms

There are no forms in #20 yet, so only the setup is needed now:
- install `django-crispy-forms` and `crispy-bootstrap5`
- add `"crispy_forms"` and `"crispy_bootstrap5"` to `INSTALLED_APPS`
- set `CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"` and `CRISPY_TEMPLATE_PACK = "bootstrap5"`

Later, in a template: `{% load crispy_forms_tags %}` and `{{ form|crispy }}`. That renders each field with its label, Bootstrap classes and its error messages under it. Nothing in #20 uses it yet; the search box in the header is a plain HTML form, since it's one input.

## 5. Making the map fill the page

Your map currently uses `height: calc(100vh - 70px)`, with the 70px guessed from the header's height. A Bootstrap header has a different height, and it changes on phones when the menu opens. Leaflet needs its container to have a real height, but you don't need a number at all. Make the page a column:

- `body`: a flex column at least as tall as the screen (Bootstrap classes `d-flex flex-column min-vh-100`)
- header and footer: their natural height
- `main`: `flex-grow-1` so it takes what's left
- on the home page, the map fills `main` (`flex-grow-1` again, or `height: 100%` with `main` as a flex container)

Then the header can change height (it does on phones, when the menu opens) and the map adjusts. Also, on phones `100vh` includes the browser's address bar, which is why pages sometimes scroll a bit; `min-vh-100` on the body is fine, but if you ever set a fixed `100vh` yourself, `100dvh` is the modern fix.

## 6. Accessibility basics in the base template

These belong in the base template, because every page gets them from there:
- `lang="en"` on `<html>`
- a **"Skip to content" link** as the first thing in the body, visible only when focused with the keyboard (Bootstrap: `visually-hidden-focusable`), pointing at `<main id="content">`
- **landmarks:** `<header>`, `<nav>`, `<main>`, `<footer>`, so screen readers can jump between them
- the **search box needs a label**. A placeholder isn't one. A visually hidden `<label>` works (`visually-hidden`)
- the menu button needs an `aria-label` ("Toggle navigation") since it only shows an icon
- **visible focus:** don't remove the focus outline. If you restyle it, keep it clearly visible on the brown header too
- messages in an element with `role="alert"` (Bootstrap's alerts have it) so they're announced

## 7. Testing the template

Use Django's test client:
- `response = self.client.get(reverse("home"))`, then `assertEqual(response.status_code, 200)`
- `assertTemplateUsed(response, "base.html")` and `assertTemplateUsed(response, "craft1/home.html")`
- `assertContains(response, 'lang="en"')` and the skip link, so the accessibility basics can't be removed by accident

The look itself (colours, mobile layout) is checked by hand: the browser's device toolbar for phone widths, and the axe extension for accessibility.

# Part 2: snippets while building

## 8. A navbar that collapses on phones

The `navbar-expand-lg` class shows the links in a row on wide screens and hides them behind the menu button below the `lg` breakpoint. The button's `data-bs-target` must match the `id` of the collapsing `div`.

```html
<header>
  <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
    <div class="container-fluid">
      <a class="navbar-brand" href="{% url 'home' %}">Site name</a>
      <button class="navbar-toggler" type="button"
              data-bs-toggle="collapse" data-bs-target="#main-nav"
              aria-controls="main-nav" aria-expanded="false"
              aria-label="Toggle navigation">
        <span class="navbar-toggler-icon"></span>
      </button>
      <div class="collapse navbar-collapse" id="main-nav">
        <form class="d-flex ms-lg-3 my-2 my-lg-0" role="search" method="get" action="#">
          <label for="site-search" class="visually-hidden">Search</label>
          <input class="form-control me-2" type="search" id="site-search" name="q" placeholder="Search">
          <button class="btn btn-light" type="submit">Search</button>
        </form>
        <ul class="navbar-nav ms-auto">
          <li class="nav-item"><a class="nav-link" href="#">Link</a></li>
        </ul>
      </div>
    </div>
  </nav>
</header>
```

`navbar-dark` makes the text and the menu icon light, for a dark background. `ms-auto` pushes the list to the right.

## 9. Overriding Bootstrap's colours

Load this after Bootstrap's CSS. Your palette goes in your own variables; Bootstrap's variables point at them.

```css
:root {
  --my-primary: #123456;        /* your colour */
  --my-primary-dark: #0b2233;   /* for hover */
  --my-primary-rgb: 18, 52, 86; /* the same colour as r, g, b */

  --bs-primary: var(--my-primary);
  --bs-primary-rgb: var(--my-primary-rgb);
  --bs-link-color: var(--my-primary);
  --bs-link-color-rgb: var(--my-primary-rgb);
  --bs-link-hover-color: var(--my-primary-dark);
}

.btn-primary {
  --bs-btn-bg: var(--my-primary);
  --bs-btn-border-color: var(--my-primary);
  --bs-btn-hover-bg: var(--my-primary-dark);
  --bs-btn-hover-border-color: var(--my-primary-dark);
  --bs-btn-active-bg: var(--my-primary-dark);
  --bs-btn-active-border-color: var(--my-primary-dark);
}
```

The `-rgb` variable has to be written out by hand: CSS can't split a hex colour into its parts. `bg-primary` needs it, because it adds an opacity to it.

## 10. A full-height layout with the map filling the rest

```html
<body class="d-flex flex-column min-vh-100">
  <header>...</header>
  <main id="content" class="flex-grow-1 d-flex flex-column">
    {% block content %}{% endblock %}
  </main>
  <footer>...</footer>
</body>
```

On the map page:

```html
{% block content %}
  <div id="map" class="flex-grow-1"></div>
{% endblock %}
```

Leaflet reads the container's size when the map is created. If the map ever shows grey tiles or only fills part of the box (for example after the layout changes), `map.invalidateSize()` makes it measure again.

## 11. Messages

```html
{% if messages %}
  <div class="container mt-3">
    {% for message in messages %}
      <div class="alert alert-{% if message.tags == 'error' %}danger{% else %}{{ message.tags }}{% endif %} alert-dismissible fade show" role="alert">
        {{ message }}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
      </div>
    {% endfor %}
  </div>
{% endif %}
```

Django's `error` level is called `danger` in Bootstrap; the other names (`success`, `info`, `warning`) match.

## 12. Settings for templates and crispy-forms

```python
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        # ...
    },
]

INSTALLED_APPS = [
    # ...
    "crispy_forms",
    "crispy_bootstrap5",
]

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"
```

## 13. A template test

```python
from django.test import TestCase
from django.urls import reverse


class HomePageTests(TestCase):
    def test_home_page_uses_the_base_template(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertTemplateUsed(response, "craft1/home.html")
```

## 14. Choosing a palette and checking contrast

Pick a small set: one main colour (header, buttons, links), a darker shade of it for hover, one accent, two light backgrounds (page and cards), a text colour and a softer text colour. More colours make pages harder to keep consistent.

Check every pair that is actually used together, not every colour against every other. The ratio formula is in WCAG; a short script or WebAIM's checker gives the numbers. For the colours you settled on:

| Foreground | Background | Ratio | AA normal text (4.5) |
| --- | --- | --- | --- |
| `#ffffff` | `#6b4226` | 8.63 | pass |
| `#2b2118` | `#faf6f0` | 14.63 | pass |
| `#2b2118` | `#f1e7da` | 12.89 | pass |
| `#6b4226` | `#faf6f0` | 8.02 | pass |
| `#9a3f1c` | `#faf6f0` | 6.29 | pass |
| `#6e6259` | `#faf6f0` | 5.49 | pass |
| `#f2c46d` | `#6b4226` | 5.30 | pass (outlines need 3:1) |

Bootstrap also has body variables you can point at the palette, so plain text and the page background follow it too: `--bs-body-bg`, `--bs-body-color` (and `--bs-body-color-rgb`), `--bs-secondary-color`, `--bs-body-font-family`. Buttons have more states than hover: set `--bs-btn-active-*` and `--bs-btn-disabled-*` as well, or a pressed or disabled button turns blue again.

## 15. Fonts without loading anything

A system font stack uses whatever the device already has, so nothing is downloaded and nothing comes from another site:

```css
--my-font-body: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
--my-font-heading: Georgia, "Times New Roman", serif;
```

Set `--bs-body-font-family` to the body stack and use the heading stack on `h1`–`h3`. A web font (Google Fonts or self-hosted) can come later if the look needs it.

## 16. Skip link and focus

Bootstrap's `visually-hidden-focusable` hides the link until it gets keyboard focus, but then it appears wherever it is in the flow. Giving it a position makes it show up clearly at the top:

```css
.skip-link:focus {
  position: absolute;
  top: .5rem;
  left: .5rem;
  z-index: 2000;
  padding: .5rem 1rem;
  background: #fff;
}
```

For focus, use `:focus-visible` (keyboard focus, not mouse clicks) and a colour that stands out on both the light page and the dark header:

```css
a:focus-visible, button:focus-visible, input:focus-visible,
select:focus-visible, textarea:focus-visible {
  outline: 3px solid var(--my-focus);
  outline-offset: 2px;
}
```

Every page should have exactly one `h1`. A page whose title is only visual, like the full-screen map, can have a `visually-hidden` one.

## 17. Placeholders in the navigation

Links for pages that don't exist yet can stay in the menu as disabled items, so the layout is final:

```html
<li class="nav-item">
  <a class="nav-link disabled" aria-disabled="true">Log in</a>
</li>
```

Leave out `href`, so the link can't be followed or focused, and add `aria-disabled` so screen readers say it's unavailable. Replace it with the real `{% url %}` when the page exists.

The search box can already submit to the home page with `method="get"` and `name="q"`. Writing the value back with `value="{{ request.GET.q }}"` keeps the typed text after searching. Django escapes it, so text like `"><script>` is shown, not run. A test can check that.

## 18. Small shared pieces for later pages

Defining these now keeps later pages consistent:

```css
/* round colour swatch, the colour comes from an inline style */
.swatch {
  display: inline-block;
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 50%;
  border: 1px solid #999;
  vertical-align: middle;
}

/* a colour with no single value, e.g. "multicolour" */
.swatch-multicolour {
  background: conic-gradient(red, yellow, green, blue, purple, red) !important;
}

/* small rounded label for materials or tools */
.tag {
  display: inline-block;
  padding: .15rem .6rem;
  border-radius: 1rem;
  font-size: .875rem;
}
```

`!important` is needed on the multicolour swatch because the template sets the swatch colour with an inline `style`, which would otherwise win. Show the colour's name next to a swatch, so colour is never the only information.

## 19. Map sizing details

With the flex layout the map fills `main`, but on a short screen (a phone held sideways) it can get very small. A `min-height` (e.g. 400px) keeps it usable; the page then scrolls instead.

