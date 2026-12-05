# Design

Project: **Indigenous Crafts Showcase**, milestone review (`main` after #40)

The design as it was built and deployed. The milestone 1 design ([DataModel.md](../Documents/DataModel.md), [ER_Diagram.png](../Documents/ER_Diagram.png), [Architecture.md](../Documents/Architecture.md), [wireframes](../Documents/wireframes/Wireframes.md)) stays unchanged as the record of the plan; this document says what the system looks like now and what changed. It was checked against `craft1/models.py`, `moderation/models.py`, `filestore/models.py`, the settings and the URL files. The requirements are in [SRS.md](SRS.md).

## 1. Overview

One Django project (`config`) with server-rendered templates (TD-02). The map is the only part that needs JavaScript: Leaflet loads the pins from one JSON view (TD-07). PostgreSQL is the database everywhere (TD-03). Moderation and category review happen in the Django admin (TD-06).

The site runs in three ways, with the same code:

| Where | Web server | Database | Photos | Settings |
| --- | --- | --- | --- | --- |
| Development | `python manage.py runserver` in a venv | PostgreSQL in Docker (`docker compose up -d db`) | On disk (`MEDIA_STORAGE=filesystem`) | `.env` |
| Docker | gunicorn in the `web` container | PostgreSQL in the `db` container | In the database | `docker-compose.yml` |
| Render | gunicorn, Python runtime | Render PostgreSQL | In the database (TD-08) | Render environment variables from `render.yaml` |

### 1.1 Request flow

```
Browser
  |  GET /crafts/12/
  v
config/urls.py  ->  craft1/urls.py, accounts/urls.py, moderation/urls.py
  |
  v
View  - checks login / owner / staff, loads data through visible_to()
  |
  v
Models  <->  PostgreSQL
  |
  v
Template (Bootstrap 5, TD-09)  ->  HTML
```

The home page is two requests: the page with an empty map, then `GET /crafts/map-data/` (with the filters), which returns the visible crafts as JSON. Photos are served from `/media/`: from disk in development, from the database by `filestore` otherwise.

### 1.2 Apps

| App | What it owns |
| --- | --- |
| `craft1` | Craft, Category, Material, Color, CraftPart, Photo, Source, CraftStory. Home page with the welcome section and map data, search and filters (`filters.py`), list, craft page, craft form with its formsets, stories, category review (`categories.py`) and material merging (`materials.py`) in the admin, the `display_name` template filter (`templatetags/people.py`), the `load_sample_data` command and the sample data |
| `accounts` | Register, log in, log out, delete account. Django's built-in User and auth views |
| `moderation` | Report. Report pages for crafts and stories, the report admin and its actions (`services.py`, `admin_actions.py`) |
| `filestore` | StoredFile, `DatabaseStorage` and the view that serves stored photos (TD-08) |
| `config` | Settings, URLs (also the admin's site name), deployment helpers (`deploy.py`), the CSRF failure view, the API documentation views |

### 1.3 Repository layout

```
SWE573Repository/
  config/          settings, urls, deploy.py, views (CSRF page, API docs)
  craft1/          models, views, forms, filters, admin, categories, materials, templatetags/, sample_data/, templates/craft1/, static/craft1/
  accounts/        views, forms, templates/accounts/
  moderation/      models, views, forms, admin, services
  filestore/       StoredFile, storage, serve view
  templates/       base.html, error pages, API docs page
  docker/          entrypoint.sh for the Docker image
  deliverables/    the release documents and openapi.yaml
  Documents/       milestone 1 documents, status codes, style guide, AI log
  Dockerfile, docker-compose.yml, render.yaml, build.sh, requirements.txt
```

## 2. Data model

### 2.1 Entities

| Entity | App | What it is |
| --- | --- | --- |
| User | Django | The built-in `auth.User`. Admins are users with `is_staff` |
| Category | craft1 | Type of craft. Starter list (approved) plus users' suggestions (pending, approved, rejected) |
| Material | craft1 | What a craft or part is made of, shared so it can be filtered |
| Color | craft1 | One of 14 fixed colours, seeded by a migration |
| Craft | craft1 | One specific handmade item, the main entity |
| CraftPart | craft1 | A part of a craft with its own materials |
| Photo | craft1 | An image of a craft, 1 to 10 per craft |
| Source | craft1 | A link or reference about a craft |
| CraftStory | craft1 | A user's own story about a craft, one per user per craft |
| Report | moderation | A report about a craft or a story |
| StoredFile | filestore | A photo file kept in the database (TD-08); not related to the other entities |

### 2.2 Fields

Required means the form or the database refuses an empty value.

**Category:** `name` (50, unique in any case), `status` (pending / approved / rejected, default pending), `suggested_by` (User, set null on delete, optional), `created_at`.

**Material:** `name` (50, unique in any case, spaces trimmed, keeps its case).

**Color:** `name` (30, unique in any case), `hex` (`#rrggbb`, a check constraint), `order`.

**Craft:**

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| name | text, 200 | yes | |
| description | long text | yes | |
| maker_name | text, 150 | no | FR-21 |
| how_made | long text | yes | |
| technique | text, 100 | no | |
| tools | text, 200 | no | comma separated |
| materials | many-to-many Material | yes, at least 1 | through the form |
| colors | many-to-many Color | no | FR-25 |
| culture | long text | yes | |
| category | Category, protect on delete | yes | can be pending |
| country | 2-letter code (django-countries) | yes | |
| latitude, longitude | decimal (9, 6) | yes | check constraints -90..90 and -180..180 |
| location_precision | exact / region | yes | default exact |
| region_name | text, 150 | when region | |
| size | text, 100 | no | |
| year_made | positive integer | no | not in the future |
| attributes | JSON | no | up to 20 text name/value pairs, names up to 50, values up to 200 (FR-27) |
| author | User, set null on delete | automatic | "deleted user" when empty |
| created_at, updated_at | date and time | automatic | |
| is_hidden, hidden_reason | flag, long text | automatic | set by admins |

Indexes on (latitude, longitude) and on `is_hidden`.

**CraftPart:** `craft` (cascade), `name` (80, unique per craft in any case), `materials` (many-to-many Material), `order`.

**Photo:** `craft` (cascade), `image` (stored as `crafts/<craft id>/<random>.jpg`), `caption` (200, optional), `alt_text` (250, required by the form), `order`, `uploaded_at`. Deleting a photo deletes its file through the storage.

**Source:** `craft` (cascade), `url` (optional), `description` (300, optional); a check constraint requires one of the two.

**CraftStory:** `craft` (cascade), `author` (cascade), `text` (up to 3000), `created_at`, `updated_at`, `is_hidden`, `hidden_reason`. Unique per (craft, author).

**Report:** `craft` (optional, cascade), `story` (optional, cascade), `reporter` (cascade), `reason` (wrong_info / inappropriate / copyright / other), `comment`, `status` (open / resolved / dismissed), `created_at`, `resolved_at`. A check constraint requires exactly one of craft and story; conditional unique constraints allow one open report per reporter per craft and per story.

**StoredFile:** `name` (255, unique), `content` (binary), `size`, `created_at`.

### 2.3 Relationships

- User 0..1 – * Craft (author), User 0..1 – * Category (suggested_by), User 1 – * CraftStory, User 1 – * Report (reporter)
- Category 1 – * Craft
- Craft * – 1..* Material, Craft * – * Color, CraftPart * – 1..* Material
- Craft 1 – 1..10 Photo, Craft 1 – * Source, Craft 1 – * CraftPart, Craft 1 – * CraftStory
- Craft 0..1 – * Report, CraftStory 0..1 – * Report (each report has exactly one of the two)

### 2.4 Changes since DataModel.md

| Entity | Change | Issue |
| --- | --- | --- |
| Category, Material | Names are unique in any case through a database constraint, but keep the case they were typed in (milestone 1: materials saved in lowercase) | #15 |
| Color | New: the fixed list of 14 colours, seeded by a migration, with a hex value for the swatch | #18 |
| Craft | `colors` (many-to-many, optional) and `attributes` (JSON) added; check constraints on latitude and longitude; indexes on the location and on `is_hidden` | #15, #17, #18 |
| CraftPart | New: name, materials (many-to-many), order | #17 |
| Photo | `alt_text` added; files get a random name under `crafts/<craft id>/` | #15, #25 |
| Source | Database constraint: a link, a description or both | #15 |
| CraftStory | New: one story per user per craft, deleted with the craft or the account, can be hidden | #19 |
| Report | Moved to the `moderation` app; can be about a craft or a story (exactly one, a check constraint); one open report per user per item (conditional unique constraints) | #19 |
| StoredFile | New, in the `filestore` app: photo files kept in the database when deployed | #30 |

The ER diagram from milestone 1 ([ER_Diagram.png](../Documents/ER_Diagram.png)) has not been redrawn yet; section 2.3 lists the relationships of the final model.

### 2.5 Rules beyond the fields

The rules from DataModel.md are implemented as planned, each in one place:

- **Location privacy (NFR-06):** `Craft.public_location()` is the only place that decides what location is shown; templates and the map data never read `latitude` / `longitude` directly. Region-only locations are rounded to 1 decimal (about 10 km).
- **Hidden content:** `visible_to(user)` on crafts and stories (not hidden, plus the user's own, all for staff) is used by every list, map and detail view.
- **Closing reports:** every admin action closes all open reports on the same item and sets `resolved_at` (`moderation/services.py`).
- **Categories:** merge moves the crafts and deletes the suggestion; reject moves the crafts and keeps the name as rejected; both in one transaction (`craft1/categories.py`).
- **Merging materials:** the kept material is added to every craft and part that used one of the merged materials, then those are deleted, in one transaction (`craft1/materials.py`). A craft or part that had both ends up with the kept material once; the kept material is never deleted.
- **Contributor names:** pages show a user through the `display_name` filter: the full name if there is one, otherwise the username, and "deleted user" when the account is gone. The admin keeps usernames.
- **Deleting:** a deleted user's crafts stay (`author` set to empty), their stories and reports go. Deleting a craft deletes its photos (with their files), parts, sources, stories and the reports about them.
- **Material filter:** `Craft.objects.with_material()` finds a material in the craft or in any of its parts, each craft once.

## 3. Cross-cutting rules

As planned in Architecture.md:

- **Permissions:** `@login_required` on every page that changes something; `get_own_craft_or_403()` for editing and deleting crafts; story pages only ever load the logged-in user's own story; staff-only work is in the admin.
- **Forms:** every change is a POST with a CSRF token; errors are listed at the top of the form (`templates/_form_errors.html`) and under each field.
- **Photos:** only `ImageField`, `photo.image.url` and `photo.image.delete()` are used, so the storage can change by setting; JPG and PNG up to 5 MB; resized to 1600 px and saved as JPEG.
- **Settings:** everything that differs between development, Docker and Render comes from environment variables (`config/settings.py`, `config/deploy.py`).
- **Errors:** custom 400, 403, 404 and 500 pages and a CSRF failure page; unexpected errors are logged with their traceback.
- **Cookies:** besides Django's `sessionid` and `csrftoken`, the home page sets `intro_hidden=1` when a visitor hides the welcome section (one year, `SameSite=Lax`, `Secure` over HTTPS). It holds only that choice. The `home` view reads it and leaves the section out of the page, so it doesn't flash before a script could hide it.

## 4. Changes to the architecture since milestone 1

| Change | Why | Issue |
| --- | --- | --- |
| A fourth app, `filestore`: the `StoredFile` model, the `DatabaseStorage` class and the view that serves stored photos | TD-08 | #30 |
| `craft1/filters.py`: one filter form and function shared by the list and the map data | FR-05 | #23 |
| Category review in `craft1/categories.py`, report actions in `moderation/services.py`, so the admin classes only call them | Testable in one place, one transaction each | #28, #29 |
| `load_sample_data` management command | Demo content on every new database | #31 |
| Error pages, a CSRF failure view and logging of unexpected errors | NFR-10 | #35 |
| `config/deploy.py`: allowed hosts, CSRF origins, HTTPS settings and the static file storage, all from environment variables | NFR-11, TD-10 | #32 |
| `render.yaml` and `build.sh`; gunicorn serves the app, WhiteNoise the static files | TD-10 | #32 |
| `Dockerfile`, `docker/entrypoint.sh` and a `web` service in `docker-compose.yml` | TD-11 | #34 |
| `deliverables/openapi.yaml`, shown with Swagger UI at `/api/docs/` | API documentation | #34 |
| `craft1/templatetags/people.py` with the `display_name` filter, used on the craft page and the report form | Contributors shown by name (FR-09) | #36 |
| `craft1/materials.py` and a merge action on the Materials page with a confirmation step; craft and part counts per material; the admin's site name set in `config/urls.py` | FR-32 | #37 |
| A welcome section on the home page with counts from the `home` view, and the `intro_hidden` cookie | FR-33 | #38 |
| A "Remove photo" button and its script on new photo rows in the craft form; the checkbox for saved photos labelled "Remove this photo" | FR-08 | #39 |
| The admin's report list shows the reported item as plain text, so Django's link on the first column opens the report; the report page keeps the links to the item | FR-17 | #40 |

The pages follow the milestone 1 wireframes: the home page with the filter row above the map (and, since #38, a welcome section above the filters that visitors can hide), the craft page with photos, a small map and the key facts beside them, and the add / edit form with the location picker. The form also has the parts added after milestone 1 (colours, other materials, parts, details, sources, a category suggestion, and "Remove photo" on new photo rows).

## 5. Technology decisions

| ID | Decision | Where |
| --- | --- | --- |
| TD-01 | Django instead of Flask | [Architecture.md](../Documents/Architecture.md) |
| TD-02 | Django templates instead of a React frontend | [Architecture.md](../Documents/Architecture.md) |
| TD-03 | PostgreSQL everywhere, configured through `DATABASE_URL` | [Architecture.md](../Documents/Architecture.md) |
| TD-04 | Leaflet with OpenStreetMap tiles, marker clustering | [Architecture.md](../Documents/Architecture.md) |
| TD-05 | django-countries for the country field | [Architecture.md](../Documents/Architecture.md) |
| TD-06 | The Django admin for moderation | [Architecture.md](../Documents/Architecture.md) |
| TD-07 | A plain `JsonResponse` for the map data | [Architecture.md](../Documents/Architecture.md) |
| TD-08 | Photos on disk in development and in the database when deployed | [Architecture.md](../Documents/Architecture.md) |
| TD-09 | Bootstrap 5 from a CDN | Below (#20) |
| TD-10 | Hosting on Render's free plan | Below (#32) |
| TD-11 | A Docker image for running the whole site locally | Below (#34) |

All eight milestone 1 decisions were kept. TD-07 also holds for the API documentation: the site has no REST framework, so the endpoints are described by hand in `openapi.yaml`, and a test checks that every URL of the site is in it.

### TD-09 Bootstrap 5 from a CDN

- **Context:** the pages are mostly data and forms, and TD-02 says templates with no build step. Every page needs the same look.
- **Decision:** Bootstrap 5 loaded from a CDN (with integrity hashes), django-crispy-forms and crispy-bootstrap5 to render Django forms as Bootstrap forms, and the project's own `style.css` on top for the colours ([StyleGuide.md](../Documents/StyleGuide.md)).
- **Alternatives:** plain CSS (everything by hand), a classless framework (too little help for the map and the form rows), Tailwind (needs a build step).
- **Consequences:** grid, forms, cards and alerts are ready. The default look is themed through CSS variables. The site depends on the CDN being reachable. Swagger UI for the API documentation is loaded the same way.

### TD-10 Hosting on Render's free plan

- **Context:** the site has to be online for the demo and grading, for free, with PostgreSQL. Free plans differ mainly in whether the database expires, whether a credit card is needed, and whether the app sleeps.
- **Decision:** Render, free web service and free Render Postgres, both described in `render.yaml` (a Blueprint). gunicorn serves the app, WhiteNoise the static files, photos are in the database (TD-08). Settings come from environment variables; the HTTPS settings only with `HTTPS_ONLY=True`.
- **Alternatives:** Render with a Neon database (doesn't expire, but a second provider and account); Railway (no real free plan for new accounts); Koyeb (credit card, very little free database time); PythonAnywhere (no PostgreSQL on the free plan, and free accounts can't reach an outside database).
- **Consequences:** the database is deleted 30 days after it is created (plus 14 days to upgrade), so the README records its expiry date and how to start over; `build.sh` reloads the sample data into a new database. The web service sleeps after 15 minutes and the first visit takes about a minute. Free services have no shell, so one-off commands (the staff demo account) run from a laptop against the database's external address. There are no backups, which is acceptable because the content can be reloaded.

### TD-11 A Docker image for running the whole site locally

- **Context:** until release 1.0 only the database ran in Docker, and the app ran in a venv, which needs Python 3.13 and the right packages on the computer. Anyone checking the project should be able to run the whole site with Docker alone.
- **Decision:** a `Dockerfile` (Python 3.13 slim, the requirements, `collectstatic` at build time, a non-root user) and a `web` service in `docker-compose.yml` next to `db`. On start, `docker/entrypoint.sh` runs `migrate` and `load_sample_data` and starts gunicorn on port 8000. The container runs like the deployed site: `DEBUG=False`, WhiteNoise for static files, photos in the database. If no `SECRET_KEY` is given, a random one is made for each start. Render keeps its Python runtime and `build.sh`.
- **Alternatives:** deploying the Docker image on Render too (one setup, but slower builds and a second way to break the working deployment just before the deadline); a separate `docker-compose` file for the full site (two files to keep in step); keeping Docker for the database only (the venv setup stays the only way to run the app).
- **Consequences:** `docker compose up --build` gives the whole site with the sample data at `http://localhost:8000`. Development in a venv keeps working, but now starts only the database: `docker compose up -d db`. The image and the deployment install from the same `requirements.txt`, but are built differently, so a change to `build.sh` also has to be made in the entrypoint. Logins in Docker end when the container restarts unless `SECRET_KEY` is set.

## 6. Planned design changes (final milestone)

The requirements planned after the demo feedback (FR-18 to FR-20, FR-34 to FR-48 in the [SRS](SRS.md)) change the design as follows. Each is recorded here in detail once it is built.

| Change | For | Reasoning | Issue |
| --- | --- | --- | --- |
| A search text column on Craft, rebuilt on save from the craft, its parts, details, materials, technique and tools, searched with PostgreSQL full-text search; the `unaccent` and `pg_trgm` extensions | FR-34 | One indexed column is simpler and faster than searching a dozen fields and tables; accents and small typos are common with craft and place names | #42 |
| A Measurement model (craft, kind, value in a base unit, the unit typed, approximate) | FR-36 | Which dimensions apply differs per craft, so fixed width/height/length columns would mostly be empty; numbers in one unit can later be filtered | #44 |
| `year_from`, `year_to` and a precision choice on Craft, replacing `year_made` | FR-37 | Covers exact, around, between, century and unknown with two numbers | #45 |
| Technique and Tool models shared like Material, each with an optional description; a data migration splits the current text fields | FR-38, FR-39 | A description belongs to one shared entry, not to every craft's text; shared entries can be merged like materials (FR-32) | #46 |
| Profile pages on top of Django's User; Follow (user to user), CraftFollow, Comment, Appreciation and Collection models | FR-18, FR-19, FR-40 to FR-45 | The community features build on public profiles; feeds are plain queries over these tables, filtered by `visible_to()` | #47 to #53 |
| Report gets a third target, a comment | FR-18 | Comments are user content, moderated like crafts and stories | #49 |
| Public latitude and longitude stored on Craft, the rounded point for region-only crafts | FR-46, NFR-06 | Filtering by map area on the exact coordinates would let someone narrow down a region-only craft's location | #55 |
| A ban with a reason on the user; contact messages stored for the admin | FR-47 | The site sends no email, so messages to the moderators are kept and listed in the admin | #57 |

The ER diagram will be redrawn once these models exist.
