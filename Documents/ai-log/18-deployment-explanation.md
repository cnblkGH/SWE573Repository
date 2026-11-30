# AI output 18: deployment (#32)

The AI assistant's explanations and code snippets for #32, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 18.

# Part 1: what the issue needs

## 1. Choosing the host

Compared with the free plans as they are now (November 2026):

- **Render:** free web service and free PostgreSQL, no credit card. The web service sleeps after 15 minutes without visitors, and the first request after that takes about a minute. The free database is deleted 30 days after it's created (14 more days to upgrade). Its disk is wiped on every deploy and restart, which is why photos are stored in the database (TD-08).
- **Render + Neon:** same app, but the database at Neon, whose free plan doesn't expire (1 GB per project, no card). A second account and provider.
- **Railway:** the free plan is $1 of usage a month, and new accounts reportedly need a paid plan before they can deploy.
- **Koyeb:** asks for a credit card, and its free database only has a few hours of compute a month.
- **PythonAnywhere:** no PostgreSQL on the free plan, and free accounts can only reach an allowlist of sites, so not an outside database either.

Decision: Render alone, accepting the 30-day database (enough for the demo window). Record it as TD-10 with these alternatives and consequences.

## 2. A Blueprint: `render.yaml`

Render can create everything from a file in the repo: the database, the web service, and the environment variables, with the database's connection string wired in (`fromDatabase` → `connectionString`). That makes the setup repeatable, which matters here because the database has to be re-created after 30 days.

- `buildCommand`: a script, `build.sh`, that installs the requirements, runs `collectstatic` and `migrate`
- `startCommand`: gunicorn bound to `0.0.0.0:$PORT`. Render tells the app which port to listen on with `$PORT`; a server only listening on 127.0.0.1 isn't reachable and the deploy times out
- `SECRET_KEY`: `generateValue: true` makes a base64 key of 44 characters, and `check --deploy` warns about keys shorter than 50 (W009). Use `sync: false` instead: Render then asks for the value in the dashboard when the Blueprint is created, and you paste one made with `get_random_secret_key()` (50 characters). It never goes into the repo
- `PYTHON_VERSION` or a `.python-version` file: without it Render uses its own default (currently 3.14); pin the version you develop with, `3.13`

Run `build.sh` with `bash build.sh` instead of `./build.sh`: on Windows the file's "executable" bit isn't kept, and `./` would fail. Make sure it has LF line endings (a `.gitattributes` line `*.sh text eol=lf`), or bash on Linux stops at the first `\r`.

Free services can't run a separate pre-deploy step, so `migrate` goes in the build script.

## 3. gunicorn and WhiteNoise

`runserver` is for development only. In production a WSGI server runs the app: gunicorn (`gunicorn config.wsgi:application`). `WEB_CONCURRENCY` sets its number of worker processes; 2 fits in the free plan's memory.

With `DEBUG=False` Django doesn't serve static files (CSS, JavaScript, the admin's files). WhiteNoise does it from inside the app:

- `STATIC_ROOT = BASE_DIR / "staticfiles"` and `collectstatic` copies every app's static files there during the build
- the middleware right after `SecurityMiddleware`
- `CompressedManifestStaticFilesStorage` gives every file a name with its content hash (`style.3f9a1c.css`) and a compressed copy, so browsers can cache them forever and still get a new version after a change

The manifest storage needs `collectstatic` to have run, or `{% static %}` fails. So only use it when `DEBUG` is off; development and the normal test run keep Django's plain storage. If you run the tests with `DEBUG=False`, run `collectstatic` first.

## 4. Settings from the environment

The same `settings.py` runs everywhere; only environment variables differ (TD-03).

- `ALLOWED_HOSTS`: Django refuses requests for other host names. Render sets `RENDER_EXTERNAL_HOSTNAME` (e.g. `indigenous-crafts.onrender.com`) in the service's environment; add it automatically
- `CSRF_TRUSTED_ORIGINS`: the same address with `https://`
- `DATABASE_URL`: from the Blueprint. `conn_health_checks=True` with `conn_max_age`: a reused connection is checked before use, so a database restart doesn't give one failed request
- `MEDIA_STORAGE=database`, `DEBUG=False`

Put the small pieces of logic (which hosts, which HTTPS settings) in functions that take the environment as a dictionary. Then they can be tested with made-up environments, which is impossible with code that runs once when `settings.py` is imported.

## 5. HTTPS settings

Render ends HTTPS at its proxy and passes the request on as HTTP, with a header `X-Forwarded-Proto: https`. Django has to be told to trust that header (`SECURE_PROXY_SSL_HEADER`), or it thinks every request is insecure and the redirect below loops forever.

Then, what `check --deploy` asks for:

- `SECURE_SSL_REDIRECT`: HTTP → HTTPS
- `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`: cookies only over HTTPS
- `SECURE_HSTS_SECONDS`: browsers remember to use HTTPS only. Start with an hour; a long value can't be taken back if something is wrong. `SECURE_HSTS_INCLUDE_SUBDOMAINS` only affects subdomains of our own address
- `SECURE_HSTS_PRELOAD`: leave it off and explain the warning (W021). Preloading is for a domain you own; ours is a subdomain of onrender.com

Switch these on with their own variable, `HTTPS_ONLY=True`, not just with `DEBUG=False`. Otherwise running locally with `DEBUG=False` (to look at the error pages, #35) would redirect to an HTTPS address that doesn't exist on a laptop.

## 6. Password rules back on

`AUTH_PASSWORD_VALIDATORS` was emptied in #24 for development. Put the four validators back; from now on test accounts on the laptop need real passwords too. The test from #24 that switches them on for itself keeps working.

## 7. No shell on the free plan

Render's free web services have no shell, so you can't run `createsuperuser` on the server. Two ways around it:

- what can run every time goes into `build.sh`: `load_sample_data` is safe to run again (#31), so the sample data comes back by itself after the database is re-created
- one-off commands run on your laptop against the Render database, using its **External Database URL** (with `?sslmode=require`) in `DATABASE_URL` for that one PowerShell window, and `MEDIA_STORAGE=database`. That's how the demo staff account is made; its password is typed into the terminal and never written down in the repo

## 8. Documentation

The README gets: the address and the database's expiry date (filled in after deploying), the one-minute wake-up, how to deploy, a table of the environment variables (locally, on Render, what for), how to run commands against the Render database, what to do when the database expires, and why `check --deploy` still shows W021.

## 9. Tests

- the settings functions with made-up environments: development hosts, Render's address added, extra hosts and origins, HTTPS settings only with `HTTPS_ONLY=True`, a longer HSTS time, the static storage depending on `DEBUG`
- WhiteNoise right after the security middleware; the password rules on
- with the HTTPS settings applied (`override_settings(**https_settings(...))`): HTTP redirected, HTTPS through the proxy header served with the HSTS header, cookies marked secure after logging in
- a weak password refused with the real settings

# Part 2: snippets while building

## 10. render.yaml

```yaml
databases:
  - name: crafts-db
    plan: free
    databaseName: crafts
    user: crafts

services:
  - type: web
    name: indigenous-crafts
    runtime: python
    plan: free
    buildCommand: bash build.sh
    startCommand: gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: crafts-db
          property: connectionString
      - key: SECRET_KEY
        sync: false
      - key: DEBUG
        value: "False"
      - key: HTTPS_ONLY
        value: "True"
      - key: MEDIA_STORAGE
        value: database
```

## 11. build.sh

```bash
#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py load_sample_data
```

`set -o errexit` stops the build at the first failing command, so a failed migration never goes live.

## 12. Settings helpers

```python
def allowed_hosts(env):
    hosts = split_list(env.get("ALLOWED_HOSTS", "localhost,127.0.0.1"))
    render_host = env.get("RENDER_EXTERNAL_HOSTNAME")
    if render_host and render_host not in hosts:
        hosts.append(render_host)
    return hosts


def https_settings(env):
    if not env_flag(env, "HTTPS_ONLY"):
        return {}
    return {
        "SECURE_PROXY_SSL_HEADER": ("HTTP_X_FORWARDED_PROTO", "https"),
        "SECURE_SSL_REDIRECT": True,
        "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True,
        "SECURE_HSTS_SECONDS": int(env.get("SECURE_HSTS_SECONDS", "3600")),
        "SECURE_HSTS_INCLUDE_SUBDOMAINS": True,
    }
```

In `settings.py`: `ALLOWED_HOSTS = allowed_hosts(os.environ)` and, at the end, `globals().update(https_settings(os.environ))`.

## 13. Testing the HTTPS settings

```python
@override_settings(**https_settings({"HTTPS_ONLY": "True"}))
class HttpsOnlyTests(TestCase):
    def test_http_is_redirected_to_https(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 301)

    def test_https_through_the_proxy(self):
        response = self.client.get(reverse("home"), HTTP_X_FORWARDED_PROTO="https")
        self.assertEqual(response["Strict-Transport-Security"], "max-age=3600; includeSubDomains")
```

## 14. One-off commands against the Render database (PowerShell)

```
$env:DATABASE_URL = "<External Database URL>?sslmode=require"
$env:MEDIA_STORAGE = "database"
python manage.py createsuperuser
Remove-Item Env:DATABASE_URL
Remove-Item Env:MEDIA_STORAGE
```
