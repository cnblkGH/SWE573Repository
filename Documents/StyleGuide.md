# Style Guide

For issue #20. How the site looks, so every page stays consistent. The values live in `craft1/static/craft1/style.css`; Bootstrap 5 (TD-09) does the layout, and our CSS changes its colours.

## Colours

Warm earth tones, matching the topic. Every colour is a CSS variable, and Bootstrap's own variables (`--bs-primary`, `--bs-link-color`, `--bs-body-bg` ...) point at them. `.btn-primary` is overridden separately, since Bootstrap's buttons don't follow `--bs-primary`.

| Variable | Hex | Used for |
| --- | --- | --- |
| `--craft-brown` | `#6b4226` | header, primary buttons, links |
| `--craft-brown-dark` | `#4f3019` | hover and active states |
| `--craft-terracotta` | `#9a3f1c` | accent, link hover, the "hidden" banner |
| `--craft-gold` | `#f2c46d` | focus outline |
| `--craft-cream` | `#faf6f0` | page background |
| `--craft-sand` | `#f1e7da` | cards, footer, material tags |
| `--craft-ink` | `#2b2118` | text |
| `--craft-muted` | `#6e6259` | secondary text |

### Contrast (WCAG AA)

AA needs 4.5:1 for normal text and 3:1 for large text and focus outlines. All pairs used on the site pass:

| Text / foreground | Background | Ratio |
| --- | --- | --- |
| white | brown (header, buttons) | 8.6:1 |
| ink | cream (page text) | 14.6:1 |
| ink | sand (cards, tags) | 12.9:1 |
| brown | cream (links) | 8.0:1 |
| terracotta | cream (link hover) | 6.3:1 |
| muted | cream (secondary text) | 5.5:1 |
| gold | brown (focus outline on the header) | 5.3:1 |

New colours only get added together with a row in this table.

## Fonts

- **Body:** the system font stack (`system-ui`, Segoe UI, Roboto, Arial...). Fast, nothing to download, and familiar on every device.
- **Headings and the site name:** Georgia (serif), for a slightly more traditional, museum-like feel.

No web fonts for now, so nothing extra is loaded from other sites.

## Layout

- Every page extends `templates/base.html`: header with the navigation (collapses into a menu button below 992 px), messages, `<main id="content">`, footer.
- The page is a flex column, so `<main>` fills the space between header and footer. Map pages put the map inside it with `flex-grow-1` (at least 400 px high).
- Content pages use Bootstrap's `container` for a readable width; the map page uses the full width.

## Shared pieces

| Piece | Class | Notes |
| --- | --- | --- |
| Craft card | `.card .craft-card` | sand background; title in the heading font; used in lists and search results |
| Colour swatch | `.swatch` + inline `background` | round, 1.5rem; **Multicolour** uses `.swatch-multicolour` (a colour wheel gradient), since it has no single hex. Always next to the colour's name, never colour alone |
| Material / tool tag | `.material-tag` | small rounded label |
| "Hidden by admin" banner | `.alert .alert-warning .hidden-banner` | shown only to the owner, with the reason |
| Messages | Bootstrap `.alert` | Django's `error` is shown as Bootstrap's `danger` |
| Buttons | `.btn-primary` for the main action, `.btn-outline-primary` for others | one main action per form |
| Forms | `{{ form\|crispy }}` | labels and error messages come from crispy-forms |

## Accessibility rules

- `lang="en"` and the viewport tag are in the base template.
- "Skip to content" link first in the page, visible when focused with the keyboard.
- Landmarks: `header`, `nav`, `main`, `footer`; one `h1` per page (visually hidden where the page has no visible title, like the map).
- Every input has a `<label>` (visually hidden is fine), never only a placeholder.
- Icon-only buttons have an `aria-label`.
- Focus is always visible: a gold outline.
- Every photo has alt text (required in the craft form, #25).
- Colour is never the only way to show something (swatches have names, errors have text).
- Before merging a page: check it with the axe browser extension. (Phone widths aren't checked anymore: NFR-01 was dropped after milestone 1, see the final SRS.)
