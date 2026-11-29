# AI output 17: error pages and error handling (#35)

The AI assistant's explanations and code snippets for #35, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 17.

# Part 1: what the issue needs

## 1. What Django already does

With `DEBUG=False`, Django handles errors itself: a `Http404` becomes a 404 response, `PermissionDenied` a 403, `SuspiciousOperation` a 400, and any other exception a 500. For each one it looks for a template with that name: `404.html`, `403.html`, `400.html`, `500.html`. If there is none, it sends a bare default page ("Not Found", "Server Error") with no layout at all.

So you don't need your own handlers for most of this. Put the four templates in the project's `templates/` folder (it's already in `TEMPLATES["DIRS"]`) and Django uses them. The status codes themselves are already tested issue by issue; this is about what people see.

With `DEBUG=True` Django shows its detailed debug pages instead, which is what you want while developing. The custom pages only appear with `DEBUG=False`, so test them with `override_settings(DEBUG=False)` (tests run with `DEBUG=False` by default anyway).

## 2. What each page should say

An error page should answer three things: what happened, in plain words; whether it's the visitor's fault; and where to go now.

- **404**: the page doesn't exist; a craft may have been removed or hidden. Links to the map and the craft list. (Hidden crafts give 404, not 403, so the page shouldn't say "hidden from you".)
- **403**: you can't open this; only the person who added it can change it, and maybe you're logged in with another account
- **400**: the request couldn't be understood; go back and try again
- **500**: something went wrong on our side, it's been logged, try again later

Give each a real `<title>` and an `<h1>`. Show the number too, but as decoration (`aria-hidden`), since "404" means nothing to most people.

## 3. Which templates can use `base.html`

The 404 and 403 views render their templates **with** the request, so `base.html`, the header, the logged-in user and the messages all work.

The 400 and 500 views render **without** the request or any context processors. `base.html` still works for 400 (`{% url %}` and `{% static %}` don't need the request; the header just shows the logged-out links). But the **500 page must not use `base.html` at all**: a 500 can be caused by the database, a template or a setting, and the page that reports it must not be able to fail for the same reason. Make `500.html` a complete, small HTML page on its own: inline CSS in the site's colours, a plain link to `/`, no template tags.

## 4. CSRF failures

A POST without a valid CSRF token (a form left open too long, or after logging out in another tab) gives a 403 from the CSRF middleware, with Django's own technical-looking page. Point `CSRF_FAILURE_VIEW` at a small view of your own that renders a friendly `403_csrf.html` with the request: "This form has expired. Go back, reload the page and try again."

The view receives a `reason`. Only show it when `DEBUG` is on: it's useful while developing, but it's no business of visitors.

## 5. Logging

With `DEBUG=False` and no `ADMINS`, Django's default logging sends unexpected errors nowhere useful: they're meant to be e-mailed to admins, and the console handler only runs when `DEBUG` is on. On the server that means a 500 would leave no trace.

Add a `LOGGING` setting that sends the `django.request` logger's errors to the console with the traceback. Hosts collect what the app writes to the console, so that's where the errors will show up. Keep the level at `ERROR`, so normal 404s (warnings) don't fill the log.

The visitor sees nothing technical; the details go only to the log.

## 6. Testing errors

- 404 and 403: normal requests (an unknown URL, someone else's hidden craft, someone else's edit URL), then check the status, the template and the text
- 400 and 500: you need a view that fails on purpose. Don't add it to the real URLs: make a test-only URL module that includes the real ones plus two small views (one raising `SuspiciousOperation`, one raising `RuntimeError`), and use it with `override_settings(ROOT_URLCONF=...)`
- the test client normally re-raises exceptions so tests fail loudly; `Client(raise_request_exception=False)` makes it return the 500 response instead
- check that the 500 page doesn't contain the exception's name or message, "Traceback", or setting names
- `self.assertLogs("django.request", level="ERROR")` checks the error was logged, and also keeps the traceback out of the test output
- CSRF: `Client(enforce_csrf_checks=True)` (normally the test client skips CSRF checks), post without a token; and post with a valid token to show the check doesn't block real forms
- with `DEBUG=True`, Django's debug 404 page still appears

## 7. A list of status codes

For the final SRS, a short table of the codes the site returns, when, and what the visitor sees. Most of them are already tested in the issue that introduced them, so the table can point to those issues.

# Part 2: snippets while building

## 8. The CSRF view

```python
def csrf_failure(request, reason=""):
    return render(
        request,
        "403_csrf.html",
        {"reason": reason if settings.DEBUG else ""},
        status=403,
    )
```

```python
CSRF_FAILURE_VIEW = "config.views.csrf_failure"
```

## 9. Logging

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}
```

`disable_existing_loggers: False` keeps Django's own loggers working.

## 10. Test-only URLs

```python
def crash(request):
    raise RuntimeError("Test crash for the 500 page")


urlpatterns = [
    path("test-crash/", crash),
    path("", include("config.urls")),
]
```

## 11. Testing the 500 page

```python
@override_settings(DEBUG=False, ROOT_URLCONF="config.test_urls")
class ErrorPageTests(TestCase):
    def test_crash(self):
        client = Client(raise_request_exception=False)
        with self.assertLogs("django.request", level="ERROR") as logs:
            response = client.get("/test-crash/")
        self.assertEqual(response.status_code, 500)
        self.assertTemplateUsed(response, "500.html")
        self.assertNotContains(response, "RuntimeError", status_code=500)
        self.assertIn("Test crash", "\n".join(logs.output))
```

`assertContains` / `assertNotContains` check the status code too (200 by default), so pass `status_code=` for error pages.
