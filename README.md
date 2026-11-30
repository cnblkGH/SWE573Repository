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

## Technology

Python, Django, PostgreSQL, Leaflet for the map, Docker.

## Deliverables

Everything handed in for the final release is in [deliverables/](deliverables/README.md): the SRS, the design, the requirement status, the API documentation, the test plan and results, the installation guide, the individual contributions and the AI usage.

The milestone 2 report is in [reports/Milestone2_Report.md](reports/Milestone2_Report.md).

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
pip install -r requirements.txt

copy .env.example .env           # macOS / Linux: cp .env.example .env
# then put a new SECRET_KEY in .env (the command is in the file)

docker compose up -d db          # starts PostgreSQL only
python manage.py migrate
python manage.py runserver
```

Then open http://127.0.0.1:8000.

If you already have PostgreSQL installed, you can skip Docker and change
`DATABASE_URL` in `.env` to point to your own database.

## Sample data

The demo content (13 crafts from 12 countries, with photos, stories, a report and a category suggestion) is in `craft1/sample_data/`. Load it after `migrate`:

```
python manage.py load_sample_data
```

- Running it again adds nothing.
- `python manage.py load_sample_data --remove` removes everything it added: the `sample-` contributors and their crafts, photos, stories and reports, and their suggested category if no other craft uses it. Stories or reports that real users wrote on sample crafts go with those crafts.
- `--without-photos` loads the crafts without photos, e.g. to try it before the photos are in `craft1/sample_data/photos/`.
- `--write-credits` writes `CREDITS.md` from the photo credits in `crafts.json`.

The sample contributors have no usable password, so nobody can log in as them. The texts were written for this project; the stories and the report are invented examples. Every photo is credited in its caption and in [CREDITS.md](CREDITS.md).

## Deployment

The site runs on [Render](https://render.com) on the free plan: one web service and one PostgreSQL database, both described in `render.yaml`.

- **Address:** https://indigenous-crafts-uhi6.onrender.com
- **Database expires on:** 2026-12-30 (created on 2026-11-30)
- **The first visit after a quiet period takes about a minute.** Free web services sleep after 15 minutes without visitors and wake up on the next request.

### Deploying

1. Push `main` to GitHub.
2. In Render: **New → Blueprint**, pick the repository, and confirm the web service `indigenous-crafts` and the database `crafts-db` from `render.yaml`. Render asks for `SECRET_KEY`: paste a new key made with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`.
3. Render runs `build.sh` (install, `collectstatic`, `migrate`, `load_sample_data`) and starts the site with gunicorn. Every push to `main` deploys again.
4. Create the demo accounts from your own computer against the Render database (see below).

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

The demo accounts (one staff account made with `createsuperuser`, one normal user registered on the site) are created this way. Their passwords are never written into the repository.

### When the database expires

Free Render databases are deleted 30 days after creation (with 14 more days to upgrade). To start over:

1. In Render, delete the expired `crafts-db` and create it again from the Blueprint (**Blueprints → Sync**).
2. Trigger a deploy of the web service. `build.sh` runs `migrate` and `load_sample_data` again.
3. Create the demo accounts again and update the expiry date above.

### `check --deploy`

`python manage.py check --deploy` with the Render settings warns only about `SECURE_HSTS_PRELOAD` (W021). That's on purpose: preloading is for a domain we own, not a subdomain of onrender.com, and it can't be undone quickly.

