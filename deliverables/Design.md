# Design

Project: **Indigenous Crafts Showcase**, final code submission (`main`, 6 December 2026)

The design as it was built and deployed. The milestone 1 design ([DataModel.md](../Documents/DataModel.md), [ER_Diagram.png](../Documents/ER_Diagram.png), [Architecture.md](../Documents/Architecture.md), [wireframes](../Documents/wireframes/Wireframes.md)) stays unchanged as the record of the plan; this document says what the system looks like now and what changed. It was checked against `craft1/models.py`, `accounts/models.py`, `moderation/models.py`, `filestore/models.py`, the migrations, the settings and the URL files. The requirements are in [SRS.md](SRS.md).

## 1. Overview

One Django project (`config`) with server-rendered templates (TD-02). JavaScript is used only where a page needs it: the maps (Leaflet, TD-04), typing in the filter lists and the technique and tool fields (Tom Select), the popovers, and small helpers in the craft form; every form also works without it. The map loads the pins from one JSON view (TD-07). PostgreSQL is the database everywhere (TD-03), with its full-text search, `pg_trgm` and `unaccent`. Moderation, category review and banning happen in the Django admin, in the site's colours (TD-06).

The site runs in three ways, with the same code:

| Where | Web server | Database | Photos | Settings | On every start or deploy |
| --- | --- | --- | --- | --- | --- |
| Development | `python manage.py runserver` in a venv | PostgreSQL in Docker (`docker compose up -d db`) | On disk (`MEDIA_STORAGE=filesystem`) | `.env` | Nothing; commands by hand |
| Docker | gunicorn in the `web` container | PostgreSQL in the `db` container | In the database | `docker-compose.yml` | `docker/entrypoint.sh`: `migrate`, `load_sample_data`, `--update`, `rebuild_search` |
| Render | gunicorn, Python runtime | Render PostgreSQL | In the database (TD-08) | Render environment variables from `render.yaml` | `build.sh`: install, `collectstatic`, the same four commands |

### 1.1 Request flow

```
Browser
  |  GET /crafts/12/
  v
config/urls.py  ->  craft1/urls.py, accounts/urls.py, moderation/urls.py
  |
  v
View  - checks login / owner / staff, loads data through visible_to()
  |     (search.py, feed.py, related.py, people.py for the bigger queries)
  v
Models  <->  PostgreSQL
  |
  v
Template (Bootstrap 5, TD-09)  ->  HTML
```

The home page is two requests: the page with an empty map, then `GET /crafts/map-data/` (with the filters, the search and the map area), which returns the visible crafts as JSON. Photos are served from `/media/`: from disk in development, from the database by `filestore` otherwise. Every page for a logged-in user also counts their unread activity (one query, `craft1/context_processors.py`).

### 1.2 Apps

| App | What it owns |
| --- | --- |
| `craft1` | The crafts and everything around them: Craft, Category, Material, Technique, Tool, Color, CraftPart, Measurement, Photo, Source, CraftStory, Comment, Follow, CraftFollow, Appreciation, Activity, Collection, CollectionItem. Home page and map data, search (`search.py`, `signals.py`) and filters (`filters.py`), list, craft page, related crafts (`related.py`), craft form with its formsets, stories, comments, profiles and People search (`people.py`), following and the feed (`feed.py`), appreciations, activity (`activity.py`), collections, the glossary, dates and units (`dates.py`, `units.py`), category review (`categories.py`) and merging (`terms.py`) in the admin, the admin theme and its "Needs attention" box, the template filters (`templatetags/`), the `load_sample_data` and `rebuild_search` commands and the sample data (`sample.py`, `sample_data/`) |
| `accounts` | Register, log in, log out, delete account; Profile and ModeratorMessage for banning (`bans.py`), the suspended page, the user admin with the ban actions |
| `moderation` | Report. Report pages for crafts, stories and comments, the report admin and its actions (`services.py`, `admin_actions.py`) |
| `filestore` | StoredFile, `DatabaseStorage` and the view that serves stored photos (TD-08) |
| `config` | Settings, URLs (also the admin's site name and start page), deployment helpers (`deploy.py`), the CSRF failure view, the API documentation views |

### 1.3 Repository layout

```
SWE573Repository/
  config/          settings, urls, deploy.py, views (CSRF page, API docs)
  craft1/          models, views, forms, filters, search, feed, related, people, activity, terms, dates, units,
                   admin, categories, materials, sample.py, management/commands/, templatetags/, sample_data/,
                   templates/craft1/, static/craft1/
  accounts/        models (Profile, ModeratorMessage), bans, views, forms, admin, templates/accounts/
  moderation/      models, views, forms, admin, services
  filestore/       StoredFile, storage, serve view
  templates/       base.html, error pages, API docs page, admin/ (base_site.html, craft_index.html)
  docker/          entrypoint.sh for the Docker image
  deliverables/    the final documents and openapi.yaml
  Documents/       milestone 1 documents, the MVP milestone review, status codes, style guide, AI log
  Dockerfile, docker-compose.yml, render.yaml, build.sh, requirements.txt, .env.example
```

## 2. Data model

### 2.1 Entities

| Entity | App | What it is |
| --- | --- | --- |
| User | Django | The built-in `auth.User`. Admins are users with `is_staff` |
| Profile | accounts | The ban of a user (0 or 1 per user, created when needed) |
| ModeratorMessage | accounts | A banned user's message to the moderators |
| Category | craft1 | Type of craft. Starter list (approved) plus users' suggestions (pending, approved, rejected) |
| Material | craft1 | What a craft or part is made of, shared so it can be filtered; can be a kind of one broader material |
| Technique, Tool | craft1 | Shared lists like Material, with a description |
| Color | craft1 | One of 14 fixed colours, seeded by a migration |
| Craft | craft1 | One specific handmade item, the main entity |
| CraftPart | craft1 | A part of a craft with its own materials |
| Measurement | craft1 | A length, width, height, depth, diameter or weight of a craft |
| Photo | craft1 | An image of a craft, 1 to 10 per craft |
| Source | craft1 | A link or reference about a craft |
| CraftStory | craft1 | A user's own story about a craft, one per user per craft |
| Comment | craft1 | A short comment on a craft |
| Follow | craft1 | A user following another user |
| CraftFollow | craft1 | A user following a craft |
| Appreciation | craft1 | A user appreciating a craft, once |
| Activity | craft1 | An event shown to a user about their own content or account |
| Collection, CollectionItem | craft1 | A user's named list of crafts, public or private, and its crafts with the date added |
| Report | moderation | A report about a craft, a story or a comment |
| StoredFile | filestore | A photo file kept in the database (TD-08); not related to the other entities |

### 2.2 Fields

Required means the form or the database refuses an empty value. Every "unique in any case" is a database constraint on `Lower(name)`.

**Category:** `name` (50, unique in any case), `status` (pending / approved / rejected, default pending), `suggested_by` (User, set null on delete, optional), `created_at`.

**Material:** `name` (50, unique in any case, keeps its case), `description` (up to 500, optional), `parent` (Material, "kind of", optional, set null on delete). One level only: not itself (`material_not_kind_of_itself`), not a material that is already a kind, and a material with kinds can't become a kind (`Material.clean()`).

**Technique, Tool:** `name` (100, unique in any case), `description` (up to 500, optional). Material, Technique and Tool share the abstract `Term`.

**Color:** `name` (30, unique in any case), `hex` (`#rrggbb`, a check constraint), `order`.

**Craft:**

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| name | text, 200 | yes | |
| description | long text | yes | |
| maker_name | text, 150 | no | FR-21 |
| how_made | long text | yes | |
| techniques | many-to-many Technique | no | FR-38 |
| tools | many-to-many Tool | no | FR-38 |
| materials | many-to-many Material | yes, at least 1 | through the form |
| colors | many-to-many Color | no | FR-25 |
| culture | long text | yes | |
| category | Category, protect on delete | yes | can be pending |
| country | 2-letter code (django-countries) | yes | |
| latitude, longitude | decimal (9, 6) | yes | check constraints -90..90 and -180..180 |
| location_precision | exact / region | yes | default exact |
| region_name | text, 150 | when region | |
| public_latitude, public_longitude | decimal (9, 6) | automatic | the point that may be shown (`public_point()`), set on every save; used by the map-area filter (FR-46) |
| size | text, 100 | no | "Size notes" next to the measurements |
| year_precision | exact / around / between / century / unknown, or empty | no | FR-37 |
| year_from, year_to | positive integers | when the precision needs them | not in the future; `craft_year_range`: `year_to` not before `year_from` |
| attributes | JSON | no | up to 20 text name/value pairs, names up to 50, values up to 200 (FR-27) |
| author | User, set null on delete | automatic | "deleted user" when empty |
| created_at, updated_at | date and time | automatic | |
| changed_at | date and time | automatic | set when an edit changes the description, materials, photos or parts (FR-43) |
| is_hidden, hidden_reason | flag, long text | automatic | set by admins |
| search_name, search_vector | text, `tsvector` | automatic | built by `craft1/search.py` (FR-34) |

Indexes on (latitude, longitude), (public_latitude, public_longitude), `is_hidden`, and a GIN index on `search_vector`.

**CraftPart:** `craft` (cascade), `name` (80, unique per craft in any case), `materials` (many-to-many Material), `order`.

**Measurement:** `craft` (cascade), `kind` (length, width, height, depth, diameter, weight), `value` (decimal, in the base unit: mm or g), `unit` (the unit it was typed in: mm, cm, m, in; g, kg), `approximate`. Constraints: one per kind per craft (`measurement_one_per_kind`), above zero, a unit that fits the kind (`measurement_unit_fits_kind`).

**Photo:** `craft` (cascade), `image` (stored as `crafts/<craft id>/<random>.jpg`), `caption` (200, optional), `alt_text` (250, required by the form), `order`, `uploaded_at`. Deleting a photo deletes its file through the storage.

**Source:** `craft` (cascade), `url` (optional), `description` (300, optional); a check constraint requires one of the two.

**CraftStory:** `craft` (cascade), `author` (cascade), `text` (up to 3000), `created_at`, `updated_at`, `is_hidden`, `hidden_reason`. Unique per (craft, author).

**Comment:** `craft` (cascade), `author` (cascade), `text` (up to 1000), `created_at`, `is_hidden`, `hidden_reason`.

**Follow:** `follower`, `followed` (both User, cascade), `created_at`. Constraints `follow_once` and `follow_not_self`.

**CraftFollow, Appreciation:** `user` (cascade), `craft` (cascade), `created_at`. One per user and craft (`craft_follow_once`, `appreciate_once`).

**Activity:** `user` (cascade), `kind` (hidden, shown, comment, appreciation, follow, craft_follow), `text` (300), `reason`, `link`, `created_at`, `read`. Indexed on (user, read).

**Collection:** `owner` (cascade), `name` (80, unique per owner in any case), `public`, `created_at`, `crafts` (many-to-many Craft through CollectionItem). **CollectionItem:** `collection` (cascade), `craft` (cascade), `added_at`; a craft once per collection.

**Report:** `craft`, `story`, `craft_comment` (each optional, cascade), `reporter` (cascade), `reason` (wrong_info / inappropriate / copyright / other), `comment`, `status` (open / resolved / dismissed), `created_at`, `resolved_at`. A check constraint requires exactly one of the three targets (`report_has_exactly_one_target`); conditional unique constraints allow one open report per reporter per craft, per story and per comment.

**Profile:** `user` (one-to-one, cascade), `banned`, `ban_reason`, `banned_at`, `banned_by` (User, set null). **ModeratorMessage:** `user` (cascade), `text` (up to 2000), `created_at`, `handled`.

**StoredFile:** `name` (255, unique), `content` (binary), `size`, `created_at`.

### 2.3 Relationships

- User 0..1 – * Craft (author), User 0..1 – * Category (suggested_by), User 1 – * CraftStory, User 1 – * Comment, User 1 – * Report (reporter)
- User 1 – 0..1 Profile, User 1 – * ModeratorMessage, User 1 – * Activity, User 1 – * Collection
- User * – * User through Follow; User * – * Craft through CraftFollow and through Appreciation
- Category 1 – * Craft
- Craft * – 1..* Material, Craft * – * Technique, Craft * – * Tool, Craft * – * Color, CraftPart * – 1..* Material, Material 0..1 – * Material (kinds)
- Craft 1 – 1..10 Photo, Craft 1 – * Source, Craft 1 – * CraftPart, Craft 1 – * Measurement (at most one per kind), Craft 1 – * CraftStory, Craft 1 – * Comment
- Collection * – * Craft through CollectionItem
- Craft 0..1 – * Report, CraftStory 0..1 – * Report, Comment 0..1 – * Report (each report has exactly one of the three)

### 2.4 Changes since DataModel.md

| Entity | Change | Issue |
| --- | --- | --- |
| Category, Material | Names are unique in any case through a database constraint, but keep the case they were typed in (milestone 1: materials saved in lowercase) | #15 |
| Color | New: the fixed list of 14 colours, seeded by a migration, with a hex value for the swatch | #18 |
| Craft | `colors` and `attributes` added; check constraints on latitude and longitude; indexes on the location and on `is_hidden` | #15, #17, #18 |
| CraftPart | New: name, materials, order | #17 |
| Photo | `alt_text` added; files get a random name under `crafts/<craft id>/` | #15, #25 |
| Source | Database constraint: a link, a description or both | #15 |
| CraftStory | New: one story per user per craft, deleted with the craft or the account, can be hidden | #19 |
| Report | Moved to the `moderation` app; about a craft, a story or (since #49) a comment, exactly one; one open report per user per item | #19, #49 |
| StoredFile | New, in the `filestore` app: photo files kept in the database when deployed | #30 |
| Craft | `search_name` and `search_vector` with a GIN index (migration 0008, `pg_trgm`) | #42 |
| Measurement | New; the free-text `size` is kept as size notes | #44 |
| Craft | `year_precision`, `year_from`, `year_to` instead of `year_made` (migration 0010) | #45 |
| Technique, Tool | New shared lists with descriptions, replacing the text fields `technique` and `tools` (migrations 0011 to 0013, with a data migration) | #46 |
| Material | `description` and `parent` (material groups) | #46 |
| – | The PostgreSQL `unaccent` extension, for People search (migration 0014) | #47 |
| Follow | New | #48 |
| Comment | New | #49 |
| CraftFollow | New; Craft gets `changed_at` | #50 |
| Appreciation | New (instead of the star ratings of milestone 1) | #51 |
| Activity | New | #52 |
| Collection, CollectionItem | New | #53 |
| Craft | `public_latitude`, `public_longitude` and their index (migration 0021 fills them) | #55 |
| Profile, ModeratorMessage | New, in the `accounts` app (its migration 0001) | #57 |

The ER diagram from milestone 1 ([ER_Diagram.png](../Documents/ER_Diagram.png)) has not been redrawn; sections 2.1 to 2.3 describe the final model.

### 2.5 Rules beyond the fields

Each rule is implemented in one place:

- **Location privacy (NFR-06):** `public_point()` and `Craft.public_location()` decide what location is shown; templates, the map data and the map-area filter never use `latitude` / `longitude` directly. Region-only locations are rounded to 1 decimal (about 10 km). The map-area filter (`in_area()` in `filters.py`) uses only the stored public point, so narrowing the area can't reveal the exact point of a region-only craft; areas across the date line work.
- **Hidden content:** `visible_to(user)` on crafts, stories and comments (not hidden, plus the user's own, all for staff) is used by every list, map, profile, collection, glossary and detail view. The feed leaves hidden content out for everyone, staff included; related crafts show a hidden craft only to its own contributor.
- **Search (FR-34):** `craft1/search.py` builds each craft's `search_vector` from its name, materials (with their broader material), part names, techniques, tools, maker, details, measurements, date made, category, country, region, contributor and the long texts, with four weights; accents are removed in Python before indexing and searching (`simple` configuration). Every word must match, as a prefix; typos are matched against the name with trigram similarity; name matches rank first. `craft1/signals.py` rebuilds a craft's text when anything in it changes; `rebuild_search` rebuilds all of them.
- **Measurements:** stored in the base unit (mm, g) with the unit typed, shown in that unit (`craft1/units.py`).
- **Date made:** `Craft.clean()` with `craft1/dates.py`: years the precision doesn't use are cleared; a century is stored as its first and last year (20th century: 1901–2000); no future years.
- **Material groups:** one level; filtering by a broader material also finds its kinds, in the craft and in its parts (`with_material()`); merging moves the kinds of the merged materials to the kept one (`craft1/terms.py`).
- **Closing reports:** every admin action closes all open reports on the same item and sets `resolved_at` (`moderation/services.py`).
- **Categories:** merge moves the crafts and deletes the suggestion; reject moves the crafts and keeps the name as rejected; both in one transaction (`craft1/categories.py`).
- **Feed (FR-42, FR-43):** four kinds of rows, selected as (id, date, kind) and combined with one `UNION ALL` in `craft1/feed.py`: new crafts of followed people, new stories of followed people or on followed crafts, new comments on followed crafts, and updates of followed crafts (`changed_at`). Your own stories and comments are left out; the page's items are loaded afterwards, so the number of queries doesn't grow.
- **Activity (FR-44):** `craft1/activity.py` writes an event for the owner when their content is hidden (with the reason) or shown again, commented on or appreciated, or when someone follows them or their craft; never for your own actions on your own content.
- **Related crafts (FR-20):** `craft1/related.py` scores every other visible craft in one query: 10 points per shared technique, 3 per tool, 2 per material, 1 for the same country; the best six with at least one shared technique, tool or material.
- **Collections:** a private collection is "not found" for everyone but its owner; only the owner changes it; its crafts go through `visible_to()`.
- **Bans (FR-47):** `accounts/bans.py`: not staff, not yourself; banning deletes the user's sessions; their contributions stay. A banned user is told about the ban only after a login with the right password, and the suspended page closes as soon as someone logs in on the same browser. At most three unhandled messages per user.
- **Contributor names:** pages show a user through the `display_name` and `profile_link` filters: the full name if there is one, otherwise the username, linked to the profile, and "deleted user" when the account is gone. The admin keeps usernames.
- **Deleting:** a deleted user's crafts stay (`author` set to empty); their stories, comments, reports, follows, appreciations, collections and activity go. Deleting a craft deletes its photos (with their files), parts, measurements, sources, stories, comments, follows, appreciations, collection items and the reports about them.
- **Sample data:** `craft1/sample.py` validates `crafts.json` completely before loading anything; only accounts whose username starts with `sample-` and that have no usable password are treated as sample contributors, so `--update` and `--remove` never touch real users. The two demo accounts marked `login` in `crafts.json` are the exception: an admin gives them a password, and they stay sample accounts.

## 3. Cross-cutting rules and pages

As planned in Architecture.md:

- **Permissions:** `@login_required` on every page that changes something; `get_own_craft_or_403()` for editing and deleting crafts; story, comment and collection pages check the owner; staff-only work is in the admin.
- **Forms:** every change is a POST with a CSRF token; errors are listed at the top of the form (`templates/_form_errors.html`) and under each field.
- **Photos:** only `ImageField`, `photo.image.url` and `photo.image.delete()` are used, so the storage can change by setting; JPG and PNG up to 5 MB; resized to 1600 px and saved as JPEG.
- **Settings:** everything that differs between development, Docker and Render comes from environment variables (`config/settings.py`, `config/deploy.py`).
- **Errors:** custom 400, 403, 404 and 500 pages and a CSRF failure page; unexpected errors are logged with their traceback.
- **Cookies:** besides Django's `sessionid` and `csrftoken`, the home page sets `intro_hidden=1` when a visitor hides the welcome section (one year, `SameSite=Lax`, `Secure` over HTTPS).
- **Look:** the site's palette ([StyleGuide.md](../Documents/StyleGuide.md)) everywhere: outline buttons in brown, map clusters brown on a gold ring, pins tinted brown, the region circle brown with a light gold fill; the admin in the same colours (`craft1/static/craft1/admin.css`), in light and dark mode, every pair at WCAG AA.

The pages follow the milestone 1 wireframes (home with the filter row above the map, the craft page with photos, a small map and the key facts beside them, the add / edit form with the location picker), with what was added since:

| Page | What it has now |
| --- | --- |
| Header | Search "Search crafts and people"; for logged-in users Feed and the account menu (My profile, My collections, Activity with the unread count, Delete account) |
| Home | Welcome section, filters (typed into), the map with "Search this area" in the toolbar above it |
| List | Cards with the appreciation count; with a search, the tabs "Crafts (n)" and "People (n)" and "Matched in …" under each result |
| Craft page | Date made, measurements and size notes, techniques, tools and materials with popovers, appreciate and follow buttons with counts, "Save to a collection", stories, comments, related crafts |
| Craft form | Techniques and tools typed with suggestions, the material checklist with kinds folded under each broader material, measurements, date made |
| Profile `/users/<username>/` | Followers and following, follow button, crafts, stories, collections; for the owner the activity and hidden items with the reason |
| Feed `/feed/`, glossary `/glossary/`, collection `/collections/<id>/`, "Account suspended" `/accounts/suspended/` | New pages |
| Admin | The site's colours; "Needs attention" on the start page (open reports, pending categories, messages from banned accounts); bans in the user list; merging of materials, techniques and tools |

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
| `craft1/templatetags/people.py` with the `display_name` filter | Contributors shown by name (FR-09) | #36 |
| Merging materials in the admin with a confirmation step; the admin's site name in `config/urls.py` | FR-32 | #37 |
| The welcome section and the `intro_hidden` cookie; "Remove photo"; the report list link | FR-33, FR-08, FR-17 | #38 to #40 |
| `load_sample_data --update`, run by `build.sh` and the entrypoint, so corrections in `crafts.json` reach the deployed site | Sample data fixes after the MVP | #41 |
| `craft1/search.py`, `craft1/signals.py`, the `rebuild_search` command (also run by `build.sh` and the entrypoint), `django.contrib.postgres` | FR-34 | #42 |
| Tom Select from a CDN with `craft1/static/craft1/searchable-select.js`, only on pages with filters or term fields | FR-35, FR-38 | #43, #46 |
| `craft1/units.py`, `craft1/dates.py` | FR-36, FR-37 | #44, #45 |
| `craft1/terms.py` (merging made general for materials, techniques and tools), the glossary view | FR-38, FR-39, FR-49 | #46 |
| `craft1/people.py`, the profile view, shared `_craft_card.html` and `_pagination.html` | FR-40, FR-41 | #47 |
| `craft1/feed.py` with one `UNION ALL` query | FR-42, FR-43 | #48, #50 |
| Comments, with reports on them in the `moderation` app | FR-18 | #49 |
| `craft1/activity.py` and the context processor `craft1.context_processors.activity` | FR-44 | #52 |
| Collections: views, templates, the profile list | FR-45 | #53 |
| `craft1/related.py` | FR-20 | #54 |
| The `bbox` filter and the public coordinates | FR-46, NFR-06 | #55 |
| `admin.css`, `templates/admin/base_site.html`, `templates/admin/craft_index.html` (the start page, set in `config/urls.py`) and the `admin_attention` template tag; no Django template copied | FR-48 | #56 |
| Models and admin in `accounts`, `accounts/bans.py`, the suspended page | FR-47 | #57 |
| The sample data gets dates, comments, follows, appreciations, collections and two demo accounts, whose passwords an admin sets | A realistic final presentation | Sample data, 6 Dec |
| JSON answers for commenting, saving to a collection and appreciating, with `Accept: application/json`; `deliverables/API.md` with three cURL scenarios | API usage scenarios for the final release | API, 6 Dec |

## 5. Technology decisions

| ID | Decision | Where |
| --- | --- | --- |
| TD-01 | Django instead of Flask | [Architecture.md](../Documents/Architecture.md) |
| TD-02 | Django templates instead of a React frontend | [Architecture.md](../Documents/Architecture.md) |
| TD-03 | PostgreSQL everywhere, configured through `DATABASE_URL` | [Architecture.md](../Documents/Architecture.md) |
| TD-04 | Leaflet with OpenStreetMap tiles, marker clustering | [Architecture.md](../Documents/Architecture.md) |
| TD-05 | django-countries for the country field | [Architecture.md](../Documents/Architecture.md) |
| TD-06 | The Django admin for moderation | [Architecture.md](../Documents/Architecture.md); themed in #56 |
| TD-07 | A plain `JsonResponse` for the map data | [Architecture.md](../Documents/Architecture.md) |
| TD-08 | Photos on disk in development and in the database when deployed | [Architecture.md](../Documents/Architecture.md) |
| TD-09 | Bootstrap 5 from a CDN | Below (#20) |
| TD-10 | Hosting on Render's free plan | Below (#32) |
| TD-11 | A Docker image for running the whole site locally | Below (#34) |

All eight milestone 1 decisions were kept. TD-03 paid off in the final milestone: the search, the trigram typo matching, accent-free People search and the feed's union query all use PostgreSQL features that SQLite wouldn't have given. TD-06: the admin was kept for moderation, banning and the glossary; instead of building a separate dashboard, its colours were changed through Django's own CSS variables and a "Needs attention" box was added to its start page (#56), so Django's admin templates still apply. TD-07 also holds for the API: the site has no REST framework. Four actions added after the MVP (commenting, saving to a collection, appreciating and taking it back) answer with a plain `JsonResponse` when the request prefers `application/json` (`wants_json()` in `craft1/views.py`, using Django's `get_preferred_type()`), and redirect as before for browsers, so there is one view per action and one set of rules. Since #58, a JSON client that isn't logged in gets 403 with an error instead of the login redirect (`login_required_or_json()`), and Swagger UI's "Try it out" also sends POST requests: the docs page is on the same site, so the browser sends the session cookie, and a request interceptor puts the CSRF token from the `csrftoken` cookie into `X-CSRFToken` and drops Swagger's prefilled form field. The endpoints are described by hand in `openapi.yaml`, and a test checks that every URL of the site is in it.

### TD-09 Bootstrap 5 from a CDN

- **Context:** the pages are mostly data and forms, and TD-02 says templates with no build step. Every page needs the same look.
- **Decision:** Bootstrap 5 loaded from a CDN (with integrity hashes), django-crispy-forms and crispy-bootstrap5 to render Django forms as Bootstrap forms, and the project's own `style.css` on top for the colours ([StyleGuide.md](../Documents/StyleGuide.md)). Tom Select 2.6.2 (#43) and Swagger UI are loaded the same way.
- **Alternatives:** plain CSS (everything by hand), a classless framework (too little help for the map and the form rows), Tailwind (needs a build step).
- **Consequences:** grid, forms, cards, popovers and alerts are ready. The default look is themed through CSS variables. The site depends on the CDNs being reachable; without them the forms still work as plain HTML.

### TD-10 Hosting on Render's free plan

- **Context:** the site has to be online for the demo and grading, for free, with PostgreSQL. Free plans differ mainly in whether the database expires, whether a credit card is needed, and whether the app sleeps.
- **Decision:** Render, free web service and free Render Postgres, both described in `render.yaml` (a Blueprint). gunicorn serves the app, WhiteNoise the static files, photos are in the database (TD-08). Settings come from environment variables; the HTTPS settings only with `HTTPS_ONLY=True`; the secret key is typed into the dashboard (`sync: false`).
- **Alternatives:** Render with a Neon database (doesn't expire, but a second provider and account); Railway (no real free plan for new accounts); Koyeb (credit card, very little free database time); PythonAnywhere (no PostgreSQL on the free plan).
- **Consequences:** the database is deleted 30 days after it is created (on 30 December 2026), so the README records its expiry date and how to start over; `build.sh` reloads the sample data into a new database. The web service sleeps after 15 minutes and the first visit takes about a minute. Free services have no shell, so one-off commands (the staff demo account) run from a laptop against the database's external address. `build.sh` runs `load_sample_data --update` on every deploy, so the sample crafts are managed by `crafts.json`: changes made to them in the admin are reset on the next deploy.

### TD-11 A Docker image for running the whole site locally

- **Context:** anyone checking the project should be able to run the whole site with Docker alone, without Python 3.13 and the packages on their computer.
- **Decision:** a `Dockerfile` (Python 3.13 slim, the requirements, `collectstatic` at build time, a non-root user) and a `web` service in `docker-compose.yml` next to `db`. On start, `docker/entrypoint.sh` runs `migrate`, `load_sample_data`, `load_sample_data --update` and `rebuild_search`, then starts gunicorn on port 8000. The container runs like the deployed site: `DEBUG=False`, WhiteNoise for static files, photos in the database. If no `SECRET_KEY` is given, a random one is made for each start. Render keeps its Python runtime and `build.sh`.
- **Alternatives:** deploying the Docker image on Render too (one setup, but slower builds and a second way to break the working deployment); a separate compose file for the full site (two files to keep in step); keeping Docker for the database only.
- **Consequences:** `docker compose up --build` gives the whole site with the sample data at `http://localhost:8000`. Development in a venv starts only the database (`docker compose up -d db`) and shares it with Docker, but keeps its photos on disk, so switching between the two needs an empty database. A change to `build.sh` also has to be made in the entrypoint. Logins in Docker end when the container restarts unless `SECRET_KEY` is set.

## 6. Changes since the MVP

The design changes planned at the MVP milestone review on 1 December 2026 were all built for the final code submission on 6 December. How each turned out compared with the plan:

| Planned change | As built | Issue |
| --- | --- | --- |
| A search text column on Craft, PostgreSQL full-text search, the `unaccent` and `pg_trgm` extensions | As planned, with a weighted `search_vector`; accents are removed in Python instead of with `unaccent`, so the indexed text and the search are normalized the same way; `unaccent` is used for People search (#47) | #42 |
| A Measurement model | As planned, one per kind per craft, with database constraints | #44 |
| `year_from`, `year_to` and a precision on Craft | As planned | #45 |
| Technique and Tool models with descriptions; a data migration splits the text fields | As planned, plus material groups (FR-49), which came up while writing the glossary | #46 |
| Profile pages; Follow, CraftFollow, Comment, Appreciation and Collection models | As planned; profiles are a page on Django's User, not a model; Activity added for FR-44 | #47 to #53 |
| Report gets a third target, a comment | As planned | #49 |
| Public latitude and longitude stored on Craft | As planned | #55 |
| A ban with a reason; contact messages stored for the admin | As planned, in a Profile model of the `accounts` app instead of `is_active`, so the user can be told why at login | #57 |
