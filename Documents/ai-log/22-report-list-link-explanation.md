# AI output 22: the report list opens the report (#40)

The AI assistant's explanation and code snippets for #40, saved unchanged. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 22.

# Part 1: what went wrong

The first column of a Django admin list is the link to the object's change page. In `ReportAdmin` the first column, "Reported", returned its own `<a>` to the reported craft or story. So the HTML was a link inside a link: browsers close the outer one and follow the inner, and clicking a row opened the craft. The report itself couldn't be opened from the list at all.

Two ways to fix it:

- `list_display_links` pointing at another column (the reason, say), keeping the item link in the first column. Then two different links sit next to each other in each row, which is confusing.
- Show the item's name as plain text in the list. Django links it to the report, like every other admin list. The report page already has "Reported" (the item in the admin) and "On the site" (the public page), so the item is one click further, through the report.

The second keeps the admin consistent. `target_link` stays for the report page; a new `target_name` is the list column.

# Part 2: snippets

```python
@admin.display(description="Reported")
def target_name(self, obj):
    return services.label(obj.target)
```

Tests: the list doesn't contain the craft's admin link any more; the item's name is a link to its report (`assertContains(..., html=True)`); the report page links to the craft or the story in the admin and on the site.
