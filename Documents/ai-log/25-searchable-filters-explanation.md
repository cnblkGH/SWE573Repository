# AI output 25: type-to-search filter lists (#43)

The AI assistant's explanations and code snippets for #43, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 25.

# Part 1: what the issue needs

## 1. A library instead of our own combobox

A select you can type into is an ARIA combobox: a text input, a popup list, arrow keys, Enter, Escape, and the right roles so a screen reader announces the options. Writing that by hand is easy to get subtly wrong. Tom Select (Apache 2.0, about 16 kB gzipped, no jQuery) does it, keeps the original `<select>` in the form and in sync, and has a Bootstrap 5 theme. The same component is reused for suggestions while typing materials, techniques and tools later (#46).

The alternatives: `<input list>` with a `<datalist>` sends the option's text, not its id, so the filter parameters would change; hiding non-matching `<option>`s doesn't work in every browser.

## 2. Loading it like Bootstrap (TD-09)

From jsDelivr, pinned to one version (2.6.2, the current one), with Subresource Integrity hashes, so a changed file on the CDN is refused by the browser. The hashes are SHA-384 of the exact files (`tom-select.complete.min.js` and the `tom-select.bootstrap5.min.css` theme).

Only the pages with filters need it (the map and the list), so the files are loaded from `_filters.html`, not `base.html`.

## 3. Keeping it a progressive enhancement

- The filter form still sends `country`, `category`, `material` and `color` as before: Tom Select writes the choice into the original select. Links, the map data and the tests keep working.
- Without JavaScript, or if the CDN can't be reached, the plain selects stay (the setup script checks that `TomSelect` exists).
- The lists to enhance are marked in the form (`data-searchable` on every select of `CraftFilterForm`), and a small static script turns each one into a Tom Select. The empty choice ("All materials") stays selectable (`allowEmptyOption`), and the whole list is shown (`maxOptions: null`).
- The search box goes into the opened list (the `dropdown_input` plugin), not into the field itself. Otherwise the current choice, "All materials" at first, sits in the field and has to be deleted before typing; with the box in the list, clicking a filter and typing filters at once, and the current choice stays visible.
- Tom Select moves the label's `for` to its own input, so the label still names the control.

## 4. Tests

The JavaScript doesn't run in Django's test client, so test what the server sends: the four selects are marked, the library and theme load with integrity hashes on the map and the list and not on other pages, the setup script exists, and filtering still works with the same parameters. The existing test that counted integrity hashes on the home page now checks Bootstrap's two hashes by value, since there are four. Typing in the lists, the keyboard and the axe check are done by hand.

# Part 2: snippets

## In the template

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/tom-select@2.6.2/dist/css/tom-select.bootstrap5.min.css"
      integrity="sha384-qNqaCnsmyTrYVwmqv4/4PcwMK8ZFAQnYPpVjWor+6cX6rKsPhebzu8vO2J3s+VZg" crossorigin="anonymous">
...
<script src="https://cdn.jsdelivr.net/npm/tom-select@2.6.2/dist/js/tom-select.complete.min.js"
        integrity="sha384-1mYKSrq1Nu5YJmWrIU9cvwWQlUyyukJJM9XMkAxY03nb/T69CK+Sn7rjFxVU3SSM" crossorigin="anonymous"></script>
```

## The setup script

```javascript
document.querySelectorAll("select[data-searchable]").forEach((select) => {
    if (typeof TomSelect === "undefined" || select.tomselect) return;
    new TomSelect(select, {
        allowEmptyOption: true,
        maxOptions: null,
        create: false,
        selectOnTab: true,
        plugins: ["dropdown_input"],
        render: {
            no_results: () => '<div class="no-results">No match</div>',
        },
    });
});
```
