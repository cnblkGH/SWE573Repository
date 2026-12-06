# AI output 38: admin in the site's style, with a "needs attention" box (#56)

The AI assistant's explanations and code snippets for #56, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 38.

# Part 1: what the issue needs

## 1. Colours without copying templates

The Django admin draws all its colours from CSS variables (`--header-bg`, `--primary`, `--button-bg`, `--link-fg` and others). One extra file loaded after Django's own can set them all, so no admin template has to be copied and the admin keeps working after Django updates. `templates/admin/base_site.html` (the template Django meant to be overridden) keeps the site name and only adds the file.

| Part | Light | Dark |
| --- | --- | --- |
| Header | dark brown `#4f3019`, the name in gold `#f2c46d` | `#2e1d10`, gold |
| Module headings | brown `#7a4b2c`, white text | `#4f3019`, cream text |
| Buttons | brown `#6b4226` | `#8a5a3a` |
| Links | brown `#6b4226`, terracotta on hover | gold |
| Page | warm off-white `#fffdfa` | `#1c1612` |

## 2. Light and dark

Django has three theme settings: light, dark and "auto" (follow the computer). The file uses the same selectors as Django: the light colours for `:root` and `html[data-theme="light"]`, the dark ones inside `@media (prefers-color-scheme: dark)` and for `html[data-theme="dark"]`. Because they are as specific as Django's and come later, they win in every case, and choosing "light" on a dark computer still gives the light colours.

## 3. Contrast (NFR-08)

Every text and background pair that the admin uses (header text and name, headings, breadcrumbs, body text, quiet text, links and their hover colour on the page, on grey rows and on selected rows, buttons in both states) must reach WCAG AA, 4.5:1. A test reads the colours from the file and computes the WCAG contrast for each pair in both themes, so a later colour change can't break it unnoticed. The lowest values are about 5.2 (quiet text on grey rows, light) and 5.8 (buttons, dark).

## 4. "Needs attention"

The admin start page gets a box above the app list with what staff should look at:

- open reports, linked to the report list filtered to open ones
- category suggestions to review (pending, without "Other"), linked to the category list filtered to pending ones

Each line is only shown to staff with permission to view that list. With nothing waiting, the box says so. The start page uses its own template (`admin.site.index_template`) that extends Django's and adds the box; a template tag counts the items.

## 5. Tests

The colour file on the login page, the start page and a list; the header and buttons in the site's browns; the same variables in both themes and in the "auto" dark case; WCAG AA for every pair; two open reports counted and linked (a dismissed one not); a pending category; nothing waiting; staff without permission.

# Part 2: snippets

## The theme selectors

```css
html[data-theme="light"],
:root {
    --header-bg: #4f3019;
    --button-bg: #6b4226;
}

@media (prefers-color-scheme: dark) {
    :root {
        --header-bg: #2e1d10;
        --button-bg: #8a5a3a;
    }
}

html[data-theme="dark"] {
    --header-bg: #2e1d10;
    --button-bg: #8a5a3a;
}
```

## The WCAG check

```python
def luminance(color):
    channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first, second):
    lighter, darker = sorted([luminance(first), luminance(second)], reverse=True)
    return (lighter + 0.05) / (darker + 0.05)
```

## The box

```python
@register.simple_tag(takes_context=True)
def needs_attention(context):
    user = context["request"].user
    items = []
    if user.has_perm("moderation.view_report"):
        count = Report.objects.filter(status=Report.Status.OPEN).count()
        if count:
            items.append({"count": count, "label": "open reports", "url": ...})
    ...
    return items
```
