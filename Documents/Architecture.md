# Architecture and Technology Decisions

Version 0.1, for issue #11. Builds on [DataModel.md](DataModel.md).

## Overview

The site is one Django project (`config`) with server-rendered templates. The map is the only part that needs JavaScript: Leaflet loads the craft pins from a small JSON view. Everything runs as one process, with PostgreSQL as the database in development and deployment.

## Request flow

```
Browser
  |  GET /crafts/12/
  v
config/urls.py  ->  craft1/urls.py
  |
  v
View (craft1/views.py)
  |  - checks permissions (login / owner / staff)
  |  - gets data through the models
  v
Models (craft1/models.py)  <->  Database (PostgreSQL)
  |
  v
Template (craft1/templates/craft1/...)  ->  HTML response
```

The map works the same way, but in two requests:

1. `GET /` returns the home page HTML with an empty map.
2. Leaflet calls `GET /crafts/map-data/` (with the filters as query parameters). The view returns JSON with the visible crafts: id, name, photo thumbnail URL, and the **public** location.

Photos are served from `MEDIA_URL` (`/media/`). In development Django serves them from the disk; when deployed, a small view serves them from the database (TD-08).

## Apps

| App | What it owns |
| --- | --- |
| `craft1` | Craft, Category, Material, Photo, Source. Home page, map data, search / filters, craft page, add / edit / delete forms, category suggestions. |
| `accounts` | Register, log in, log out, delete account. Uses Django's built-in User and auth views; no custom user model. |
| `moderation` | Report model, the report form, and the admin actions for reports (hide / delete / dismiss, closing all reports for a craft). |

The name `craft1` stays as it is. It's already used in the URLs, templates and static folders.

Category review (UC-10) is done in the Django admin, so it stays in `craft1/admin.py` and doesn't need its own app.

```
SWE573Repository/
  config/          settings, root urls
  craft1/          models, views, forms, templates/craft1/, static/craft1/
  accounts/        views, forms, templates/accounts/
  moderation/      models, views, admin
  Documents/
  media/           uploaded photos (not in git)
  manage.py
  requirements.txt
```

## Cross-cutting rules

These rules apply to more than one view, so each one is written in one place:

### Permissions

- **Login required:** add, edit, delete, report and suggest category use `LoginRequiredMixin` / `@login_required`. Not logged in -> redirect to login, then back.
- **Owner only:** edit and delete use one helper, `get_own_craft_or_403(request, pk)`, that loads the craft and raises `PermissionDenied` if `craft.author != request.user`. Crafts whose author was deleted (`author = None`) can only be edited by staff.
- **Staff only:** moderation and category review use the Django admin, so only users with `is_staff` can reach them.
- **Hidden crafts:** one queryset method, `Craft.objects.visible_to(user)`, returns crafts that are not hidden, plus the user's own hidden ones. All list, search, map and detail views use it. Visitors get 404 for hidden crafts.

### Location privacy (NFR-06)

- The exact coordinates are always stored.
- Templates and JSON never read `latitude` / `longitude` directly. They use `craft.public_location()`, which returns the exact point when precision is "exact", and the point rounded to 1 decimal (about 10 km) plus `region_name` when precision is "region".
- The rounding happens on the server, so the exact point never reaches the browser, not even in the page source.

### Photos

- Where files are kept depends on one setting, `MEDIA_STORAGE` (TD-08): `filesystem` in development, `database` when deployed.
- Code rules, so switching the storage never needs code changes:
  - only use `ImageField`, `photo.image.url` and `photo.image.delete()`. Never build paths with `MEDIA_ROOT` or use `os.remove()`
  - `ImageField` needs Pillow
- The form checks the type (jpg, png) and size (max 5 MB) before saving (NFR-07).
- Every photo is resized on upload with Pillow to max 1600 px on the long side and saved as JPEG. Phone photos are huge, and this keeps the database small and pages fast (NFR-03).
- File names are unique (`crafts/<craft id>/<random>.jpg`). A changed photo gets a new name, so images can be cached by the browser for a long time.
- Deleting a craft or a photo also deletes the stored file (signal or overridden `delete()`). Django doesn't do this by itself.

### Settings

- `SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'`. Without it, OpenStreetMap blocks the map tiles (we hit this in #8).
- The database comes from `DATABASE_URL` (TD-03), read from a local `.env` file that is not in git (.gitignore already has `.env`). `SECRET_KEY` and `DEBUG` move there too. A `.env.example` lists the variables with dummy values.

## Technology decisions

### TD-01 Django instead of Flask

- **Context:** the site needs user accounts, forms with validation, file uploads, an admin to moderate content, and a relational database.
- **Decision:** Django.
- **Alternatives:** Flask. It's smaller and more flexible, but auth, an admin, forms and an ORM would each be a separate extension to pick and connect.
- **Consequences:** a lot works out of the box (auth, admin for moderation, migrations). Less freedom in structure, but I don't need it. I've also used Django a bit before.

### TD-02 Django templates instead of a React frontend

- **Context:** most pages are forms and detail pages. Only the map is interactive.
- **Decision:** server-rendered Django templates, with plain JavaScript and Leaflet just for the map.
- **Alternatives:** React + Django REST Framework. That means two projects, an API for every page, and token or session auth across both.
- **Consequences:** much less code and one deployment. Pages reload on every action, which is fine here. If a richer interface is needed later, the map-data view is already JSON and can grow into an API.

### TD-03 PostgreSQL everywhere

- **Context:** the deployed site needs a real database, and development should behave the same as production. If development stays on SQLite while the docs say PostgreSQL, the docs and the code don't match, and PostgreSQL-only behaviour (some search features, stricter types and constraints) only shows up after deploying.
- **Decision:** PostgreSQL in development, tests and deployment. SQLite is not used.
  - The connection is one environment variable, `DATABASE_URL` (e.g. `postgres://user:password@localhost:5432/crafts`), read with the `dj-database-url` package. Same format locally and on the host, which usually gives you exactly this URL.
  - Locally, PostgreSQL runs from a small `docker-compose.yml` with only a `db` service. A normal local install also works, as long as `DATABASE_URL` points to it.
  - The switch happens now, before any models exist, so there is no data to move.
- **Alternatives:** SQLite locally and PostgreSQL only when deployed. Easier to start, but the two behave differently in places (case-sensitive search, type checks, constraints), so bugs could show up only after deploying.
- **Consequences:** what works locally works the same on the server. Setup is heavier: PostgreSQL has to be installed locally (or run in Docker), and the README needs those steps. Needs `psycopg` and `dj-database-url` in requirements.txt. The connection details go in `DATABASE_URL`, not settings.py, and a `.env.example` shows the format. The db.sqlite3 file from #8 can be deleted once the switch is done.

### TD-04 Leaflet with OpenStreetMap tiles

- **Context:** the map is the main feature (FR-04, FR-05, FR-14).
- **Decision:** Leaflet (open source JS map library) with OpenStreetMap's standard tiles. Leaflet.markercluster for grouping pins (NFR-04).
- **Alternatives:** Google Maps or Mapbox. Both need an API key and billing setup; free tiers have limits.
- **Consequences:** free, with no key. OSM's tile usage policy has to be followed: send a referrer, use `tile.openstreetmap.org`, keep traffic light, and show the attribution. Fine for a student project, but a real launch would need a tile provider.

### TD-05 django-countries for the country field

- **Context:** crafts need a country for filtering (FR-03), even when only the region is shown.
- **Decision:** the `django-countries` package (`CountryField`).
- **Alternatives:** a hard-coded choices list, or a Country table (see DataModel.md discussion).
- **Consequences:** an up-to-date ISO list and dropdown for free, plus one more dependency. It stores the 2-letter code, so switching away later is easy.

### TD-06 Django admin for moderation

- **Context:** admins must review reports (FR-17) and category suggestions (FR-24).
- **Decision:** use the Django admin with custom actions ("hide craft", "dismiss reports", "approve / merge category") instead of building moderation pages.
- **Alternatives:** custom staff pages in the site.
- **Consequences:** much faster to build, and only staff can reach it. It looks like the Django admin, not the site, which is fine for a moderator tool.

### TD-07 Plain JsonResponse for the map data

- **Context:** the map needs the visible crafts as JSON (`/crafts/map-data/`). It's the only JSON endpoint, and it's read-only.
- **Decision:** a normal Django view that builds a list of dicts (using `public_location()`) and returns `JsonResponse`.
- **Alternatives:** Django REST Framework. It brings serializers, browsable API, auth and pagination, but that's a big dependency for one endpoint.
- **Consequences:** no extra package, and the privacy rule stays visible in one small function. If more endpoints are needed later (or a mobile app), switching to DRF is the moment to do it.

### TD-08 Photos stored in the database when deployed

- **Context:** free hosting plans usually have no persistent disk, so uploaded files disappear on every redeploy or restart, while the database is kept. Photos are a Must (FR-07). Object storage (S3-style buckets) is the usual answer, but it means another account and keys, and some providers want a credit card even for the free tier.
- **Decision:**
  - A small custom storage class (`DatabaseStorage`, a subclass of Django's `Storage`) keeps each file in a `StoredFile` table (name, content as `BinaryField`, size, created_at).
  - A view serves them at `/media/<name>` with `Cache-Control: public, max-age=31536000, immutable` and `X-Content-Type-Options: nosniff`, so each image is only read from the database the first time a browser sees it.
  - `MEDIA_STORAGE` (environment variable) picks the backend: `filesystem` (default, development) or `database` (deployment). `STORAGES["default"]` is set from it.
- **Alternatives:**
  - Local disk on a host with a persistent volume. Simplest, but usually not on free plans.
  - Object storage through `django-storages`. The standard solution and better for many or large files, but extra setup and possibly a credit card.
  - An image service like Cloudinary. Adds resizing too, but it's another external dependency with free-tier limits.
- **Consequences:**
  - Photos survive redeploys and are backed up together with the database. No extra service or keys.
  - The database grows with every photo, and free databases have small size limits. That's why resizing on upload is required, not optional.
  - Every first view of an image goes through Django. Fine for this project's traffic.
  - About 60 lines of code plus a test: save, read, serve and delete a file through the storage, and upload a photo through the form and read it back.
  - If the project grows, switching to object storage means adding `django-storages` as a third `MEDIA_STORAGE` value. The code rules in the Photos section keep that a settings change.

## Open points

- Where to deploy. The host's PostgreSQL needs checking: some free plans delete the database after a while or have a small size limit, which matters more now that photos are stored in it (TD-08).

