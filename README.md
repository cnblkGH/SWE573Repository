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

Python, Django, PostgreSQL, Leaflet for the map.

## Running locally

Requirements: Python 3.13, Docker Desktop (for the database).

```
git clone <repo url>
cd SWE573Repository

python -m venv .venv
.venv\Scripts\activate          # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt

copy .env.example .env           # macOS / Linux: cp .env.example .env
# then put a new SECRET_KEY in .env (the command is in the file)

docker compose up -d             # starts PostgreSQL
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
