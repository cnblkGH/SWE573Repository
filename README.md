# SWE573 – Software Development Practice

This repository holds my project for SWE573 Software Development Practice.

## Project: Indigenous Crafts Showcase

A web application where people can view and share indigenous and handmade crafts
from around the world. Each craft has its own page with what it is, how it is made,
the materials and tools used, the culture it comes from, and where it is made,
shown on a map.

## Problem

Information about indigenous crafts is spread across museum archives, academic
papers, and personal blogs. It is hard to browse crafts in one place, or to see
where they come from and how they relate to each other.

## Target Users

- People interested in world cultures and traditional crafts
- Students, educators, and researchers
- Artisans and contributors who want to document crafts they know

## Goals

- Let anyone browse and search crafts without an account.
- Let registered users share crafts with photos, descriptions, and locations.
- Show where each craft comes from on a map.
- Keep content trustworthy through reporting and moderation.

## Features

- **Map and list:** every craft as a pin on a clustered world map and as a card in a list, with the same search and filters (country, category, material, colour; the filter lists can be typed into). "Search this area" limits both to the part of the map on screen.
- **Search across everything on a craft page:** name, description, culture, techniques, tools, maker, materials (also those of its parts), part names, details, measurements, date made, category, country, region and contributor; accents and small typos are ignored, name matches come first, and each result says where it matched. A "People" tab finds contributors.
- **Craft pages:** photos with credits, maker, techniques, tools and materials with short descriptions (and a glossary page), parts with their own materials, details, measurements with units, a date made with its precision (exact, around, between, century, unknown), colours, sources, the location (only the region when the contributor chose so), and related crafts.
- **Contributing:** registered users add, edit and delete their own crafts, pick the location on a map, suggest categories, type new materials, techniques and tools, write one story per craft and comment.
- **Community:** profile pages, following people and crafts, a feed, appreciating crafts, public and private collections, and activity for owners (comments, appreciations, follows, hidden content with the reason).
- **Moderation:** reports on crafts, stories and comments; in the admin, in the site's colours with a "Needs attention" box: hiding, unhiding, deleting and dismissing, reviewing category suggestions, merging duplicate materials, techniques and tools, material groups, and banning users with a reason (they can write to the moderators).

## Technology

Python 3.13, Django 6.1, PostgreSQL 17, Bootstrap 5, Leaflet for the map, Tom Select for the filter lists, Docker; deployed on Render.

## Deliverables

The API documentation is live at https://indigenous-crafts-uhi6.onrender.com/api/docs/, and three usage scenarios with cURL commands are in [deliverables/API.md](deliverables/API.md).

Everything handed in is in [deliverables/](deliverables/README.md): the SRS, the design, the requirement status, the API documentation, the test plan and results, the installation guide, the individual contributions and the AI usage.

The milestone 2 report is in [reports/m2_Bilik.md](reports/m2_Bilik.md).

## Running with Docker

With only Docker installed:

```
docker compose up --build
```

Then open http://localhost:8000. The site runs with the sample data, like the deployed one. Details, system requirements and troubleshooting are in [deliverables/Installation.md](deliverables/Installation.md).

## Running locally

For development and the tests. Requirements: Python 3.13, Docker Desktop (for the database).

```
git clone <repo url>
cd SWE573Repository

python -m venv .venv
.venv\Scripts\activate          # macOS / Linux: source .venv/bin/activate
python -m pip install -r requirements.txt

copy .env.example .env           # macOS / Linux: cp .env.example .env
# then put a new SECRET_KEY in .env (the command is in the file)

docker compose up -d db          # starts PostgreSQL only
python manage.py migrate
python manage.py load_sample_data
python manage.py rebuild_search
python manage.py runserver
```

Then open http://127.0.0.1:8000.

If you already have PostgreSQL installed, you can skip Docker and change
`DATABASE_URL` in `.env` to point to your own database.

## Sample data

The demo content is in `craft1/sample_data/`: 23 crafts from 13 countries with 25 licensed photos, descriptions for the glossary, 11 sample contributors, 19 stories, 15 comments, follows, appreciations, collections, 4 reports and a category suggestion, dated between 24 October and 4 December 2026. Load it after `migrate`:

```
python manage.py load_sample_data
```

- Running it again adds nothing.
- `--update` updates the sample crafts already loaded from `crafts.json` (dates, maker, details, techniques, tools, measurements, materials, stories, captions) and adds missing comments, follows, appreciations and collections. Docker and `build.sh` run it on every start and deploy, so corrections reach the deployed site.
- After loading into a database that already has crafts, run `python manage.py rebuild_search`.
- `python manage.py load_sample_data --remove` removes everything it added: the `sample-` contributors and their crafts, photos, stories and reports, and their suggested category if no other craft uses it. Stories or reports that real users wrote on sample crafts go with those crafts.
- `--without-photos` loads the crafts without photos, e.g. to try it before the photos are in `craft1/sample_data/photos/`.
- `--write-credits` writes `CREDITS.md` from the photo credits in `crafts.json`.

Two sample contributors can log in: `sample-zeynep` (a normal user, for the demonstration) and `sample-craftsoutlet` (a spam account, for the moderation). They are loaded without a password like the others; an admin sets their passwords in the admin (Users → the account → Password), so the passwords are never in the repository. Nobody can log in as the other sample contributors. The texts were written for this project; the stories and the report are invented examples. Every photo is credited in its caption and in [CREDITS.md](CREDITS.md).

## Deployment

The site runs on [Render](https://render.com) on the free plan: one web service and one PostgreSQL database, both described in `render.yaml`.

- **Address:** https://indigenous-crafts-uhi6.onrender.com
- **Database expires on:** 2026-12-30 (created on 2026-11-30)
- **The first visit after a quiet period takes about a minute.** Free web services sleep after 15 minutes without visitors and wake up on the next request.

### Deploying

1. Push `main` to GitHub.
2. In Render: **New → Blueprint**, pick the repository, and confirm the web service `indigenous-crafts` and the database `crafts-db` from `render.yaml`. Render asks for `SECRET_KEY`: paste a new key made with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`.
3. Render runs `build.sh` (install, `collectstatic`, `migrate`, `load_sample_data`, `load_sample_data --update`, `rebuild_search`) and starts the site with gunicorn. Every push to `main` deploys again.
4. Create the staff demo account from your own computer against the Render database (see below).

### Environment variables

| Variable | Locally | On Render | What it's for |
| --- | --- | --- | --- |
| `SECRET_KEY` | in `.env` | typed into the Render dashboard when the Blueprint is created (`sync: false`), made with `get_random_secret_key()` | signing sessions and tokens; never the same as locally, never in the repository |
| `DEBUG` | `True` | `False` | detailed error pages; never on in production |
| `DATABASE_URL` | Docker database | from `crafts-db` | the PostgreSQL connection |
| `MEDIA_STORAGE` | `filesystem` | `database` | where photos are kept (TD-08); Render's disk is wiped on every deploy |
| `HTTPS_ONLY` | not set | `True` | HTTPS redirect, secure cookies, HSTS |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | not needed | Render's address is added automatically from `RENDER_EXTERNAL_HOSTNAME` |
| `CSRF_TRUSTED_ORIGINS` | not set | not needed | extra origins; Render's address is added automatically |
| `SECURE_HSTS_SECONDS` | not set | optional (default 3600) | how long browsers must use HTTPS |
| `WEB_CONCURRENCY` | not set | `2` | gunicorn workers |

### Running commands against the Render database

Free Render services have no shell, so one-off commands run on your own computer with the database's **External Database URL** (Render dashboard → `crafts-db` → Connect), in PowerShell:

```
$env:DATABASE_URL = "<External Database URL>?sslmode=require"
$env:MEDIA_STORAGE = "database"
python manage.py createsuperuser
Remove-Item Env:DATABASE_URL
Remove-Item Env:MEDIA_STORAGE
```

The staff demo account is created this way; with it, set the passwords of `sample-zeynep` and `sample-craftsoutlet` in the admin. The passwords are never written into the repository.

### When the database expires

Free Render databases are deleted 30 days after creation (with 14 more days to upgrade). To start over:

1. In Render, delete the expired `crafts-db` and create it again from the Blueprint (**Blueprints → Sync**).
2. Trigger a deploy of the web service. `build.sh` runs `migrate`, `load_sample_data` and `rebuild_search` again.
3. Create the staff demo account again, set the demo accounts' passwords in the admin, and update the expiry date above.

### `check --deploy`

`python manage.py check --deploy` with the Render settings warns only about `SECURE_HSTS_PRELOAD` (W021). That's on purpose: preloading is for a domain we own, not a subdomain of onrender.com, and it can't be undone quickly.

