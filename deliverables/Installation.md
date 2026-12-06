# Installation

Project: **Indigenous Crafts Showcase**, final code submission (`main`, 6 December 2026)

There are two ways to run the site on your own computer:

- **A. With Docker only:** the whole site (app and database) in containers. The quickest way to try it; nothing else to install.
- **B. For development:** the app in a Python virtual environment, the database in Docker. Needed to run the tests and to change the code.

The deployed site needs neither: <https://indigenous-crafts-uhi6.onrender.com>. How it is deployed is in section 9.

## 1. System requirements

| | A. Docker only | B. Development |
| --- | --- | --- |
| Operating system | Windows 10/11, macOS or Linux | Windows 10/11, macOS or Linux (the commands below are for Windows PowerShell, with the macOS / Linux version where it differs) |
| Docker | Docker Desktop (Windows: with WSL 2) or Docker Engine with Compose v2 (`docker compose`, not `docker-compose`) | Same, for the database only; or your own PostgreSQL 17 |
| Python | Not needed | **Python 3.13** (the version used for development, tests and the deployment; `.python-version`) |
| Git | To clone the repository | To clone the repository |
| Free ports | 8000 (site), 5432 (database) | 8000, 5432 |
| Disk | About 1.5 GB for the images | About 1 GB for the database image and the virtual environment |
| Memory | 4 GB free for Docker | Same |
| Internet | For building the image, and in the browser for the map tiles, Bootstrap, Leaflet, Tom Select and Swagger UI (loaded from CDNs) | Same, plus PyPI for `pip install` |

The site was built and tested for desktop browsers (NFR-01 was dropped). Any current Chrome, Edge, Firefox or Safari works.

## 2. Get the code

```
git clone https://github.com/cnblkGH/SWE573Repository.git
cd SWE573Repository
```

All the commands below are run from this folder.

## 3. A. Run everything with Docker

### 3.1 Start

```
docker compose up --build
```

The first build takes a few minutes. The log then shows the migrations, the sample data being loaded and gunicorn starting:

```
web-1  | Added 23 crafts, 25 photos, 11 contributors, 19 stories, 4 reports, 1 suggested category, …, 15 comments, 22 follows, 8 followed crafts, 37 appreciations, 5 collections.
web-1  | …
web-1  | Rebuilt the search text of 23 crafts.
web-1  | [INFO] Listening at: http://0.0.0.0:8000 (1)
```

The terminal then stays at that line: the site is running. Open <http://localhost:8000>. You should see the welcome section and the map with the 23 sample crafts and their photos. The API documentation is at <http://localhost:8000/api/docs/>.

If the start stops with `Bind for 0.0.0.0:8000 failed: port is already allocated`, another program or container uses port 8000; see section 10.

What the containers do:

- `db`: PostgreSQL 17, with the data in the Docker volume `pgdata`.
- `web`: the app built from the `Dockerfile` (Python 3.13, gunicorn). On every start `docker/entrypoint.sh` runs `migrate`, `load_sample_data` (which adds nothing the second time), `load_sample_data --update` and `rebuild_search`. It runs like the deployed site: `DEBUG=False`, static files through WhiteNoise, photos stored in the database.
- No `SECRET_KEY` is needed: a random one is made on every start (the log says so), so logins end when the container restarts. To keep them, add `SECRET_KEY: <your key>` under `web` → `environment` in `docker-compose.yml` (on your computer only, don't commit it).

### 3.2 Accounts

| Account | How to get it | What to try |
| --- | --- | --- |
| A new user | "Register" on the site | Add a craft, write a story, comment, follow, appreciate, save to a collection |
| A staff account | `createsuperuser`, below | The admin: reports, categories, materials, techniques and tools, banning users |
| `sample-zeynep` | A password set in the admin, below | Zeynep Arslan, a normal user: her feed, her public and private collections, her profile with activity |
| `sample-craftsoutlet` | A password set in the admin, below | A spam account: after a staff member bans it, logging in shows the "Account suspended" page |

To create the staff account, while the site is running, in a **second** terminal in the same folder:

```
docker compose run --rm web python manage.py createsuperuser
```

Answer the questions (username, email, password twice). Then log in at <http://localhost:8000/admin/>; the start page is titled "Indigenous Crafts Showcase Administration" and has a "Needs attention" box with the four open reports (two of them on spam comments) and the pending category suggestion.

The sample contributors are loaded without a usable password, so nobody can log in as them. To use the two demo accounts, give them a password in the admin (the password is never written in the repository):

1. In the admin, open **Users** and click `sample-zeynep`.
2. Under **Password**, click the link to set a password ("Set password" or "Reset password"; if the form asks about password-based authentication, choose "Enabled").
3. Type the password twice and save. Do the same for `sample-craftsoutlet`.

The accounts keep these passwords until the database is emptied (`docker compose down -v`); then set them again.

### 3.3 Stop and start again

| Command | What it does |
| --- | --- |
| `Ctrl+C` in the first terminal, or `docker compose stop` | Stops the containers; the data stays |
| `docker compose up` | Starts them again (add `--build` after changing the code) |
| `docker compose down` | Removes the containers; the data stays in the volume |
| `docker compose down -v` | Removes the containers **and the database**; the next start loads the sample data again |

## 4. B. Development setup

### 4.1 Install

Windows PowerShell:

```
py -3.13 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

macOS / Linux:

```
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Use `python -m pip`, not `pip`: it makes sure the packages go into the virtual environment (see section 10). The prompt shows `(.venv)` while it is active; `python --version` should print `Python 3.13.x`.

### 4.2 Settings

```
copy .env.example .env                  # macOS / Linux: cp .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Open `.env` in a text editor, put the printed key after `SECRET_KEY=`. The other values already match the Docker database. Never commit `.env`.

| Variable | Development value | What it's for |
| --- | --- | --- |
| `SECRET_KEY` | your own key | signing sessions; the site doesn't start without it |
| `DEBUG` | `True` | Django's detailed error pages; never on in production |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | which addresses the site answers on |
| `DATABASE_URL` | `postgres://crafts:crafts@localhost:5432/crafts` | the database (TD-03) |
| `MEDIA_STORAGE` | `filesystem` | photos in the `media/` folder; `database` stores them in the database like Docker and the deployed site (TD-08) |

The server-only variables (`HTTPS_ONLY`, `SECURE_HSTS_SECONDS`, `CSRF_TRUSTED_ORIGINS`, `WEB_CONCURRENCY`) are explained in the [README](../README.md#environment-variables); leave them out locally.

### 4.3 Database and first start

```
docker compose up -d db
python manage.py migrate
python manage.py load_sample_data
python manage.py rebuild_search
python manage.py createsuperuser
python manage.py runserver
```

Start **only `db`**: `docker compose up -d` without `db` also starts the `web` container, which takes port 8000 from `runserver`.

Expected: `migrate` ends with the `accounts`, `craft1` (0001 to 0021), `filestore` and `moderation` migrations applied; `load_sample_data` prints the `Added 23 crafts, …` line from 3.1; `rebuild_search` prints `Rebuilt the search text of 23 crafts.` Open <http://127.0.0.1:8000>; the admin is at <http://127.0.0.1:8000/admin/>.

The development setup and Docker (A) use **the same database**, but keep photos in different places (`media/` here, the database in Docker). Crafts loaded or added in one setup show without photos in the other. To switch cleanly, start with an empty database: `docker compose down -v`, then the steps above (or `docker compose up --build` for A).

With your own PostgreSQL instead of Docker, create a database and a user that owns it (the migrations create the `pg_trgm` and `unaccent` extensions, which needs the owner) and change `DATABASE_URL` in `.env`.

## 5. Sample data

`python manage.py load_sample_data` ([crafts.json](../craft1/sample_data/crafts.json)) loads everything the demonstration needs:

- 23 crafts from 13 countries, with 25 freely licensed photos (credited under each photo and in [CREDITS.md](../CREDITS.md)), measurements, dates made, parts, details, sources;
- descriptions for all 21 techniques, 47 tools and 32 materials, and the material groups (Wood, Wool, Glass, Silk, Paint), shown in the [glossary](http://localhost:8000/glossary/);
- 11 sample contributors with full names, 19 personal stories and 15 comments, including questions answered by other contributors;
- 22 follows, 8 followed crafts, 37 appreciations and 5 collections (3 public, 2 private), so profiles, feeds and the related crafts have content;
- 4 open reports (2 on crafts, 2 on spam comments) and 1 pending category suggestion, for the admin;
- dates between 24 October and 4 December 2026 on every craft, story, comment, follow, appreciation and collection.

Running it again adds nothing. Options:

| Option | What it does |
| --- | --- |
| `--update` | Updates the sample crafts already loaded (dates, maker, details, techniques, tools, measurements, materials, stories, captions) and adds missing comments, follows, appreciations and collections; Docker and the deployment run it on every start |
| `--remove` | Removes everything it added, and nothing else |
| `--without-photos` | Loads the crafts without photos |
| `--write-credits` | Writes `CREDITS.md` from the photo credits in `crafts.json` |

After loading into a database that already has crafts, run `python manage.py rebuild_search` (Docker and the deployment do).

Sample contributors have usernames starting with `sample-` and are loaded without a usable password, so nobody can log in as them. The two marked `"login": true` in `crafts.json` (`sample-zeynep`, `sample-craftsoutlet`) are the demo accounts: give them a password in the admin (section 3.2). They stay sample accounts after that, so `--update` and `--remove` still handle them.

## 6. Running the tests

In the development setup (section 4), with the database running and the virtual environment active:

```
python manage.py test
```

The tests create their own empty test database (`test_crafts`; the `crafts` user is allowed to), so your data isn't touched. Expected, after about 25 minutes on a laptop: `Ran 616 tests` and `OK`. If a previous run was interrupted, Django asks whether to delete the old test database: answer `yes`.

**Verbose output and coverage**, saved as the files in [test-results/](test-results/). In PowerShell, run them through `cmd` so the files are plain UTF-8 text; this runs the suite once and writes both files:

```
cmd /c "set PYTHONUTF8=1&& coverage run manage.py test -v 2 > deliverables\test-results\unit-tests.txt 2>&1 && coverage report > deliverables\test-results\coverage.txt"
```

macOS / Linux:

```
coverage run manage.py test -v 2 > deliverables/test-results/unit-tests.txt 2>&1 && coverage report > deliverables/test-results/coverage.txt
```

`coverage report` measures only the project's own code: `.coveragerc` leaves out the virtual environment, migrations and the tests themselves. `coverage html` makes a browsable report in `htmlcov/`.

**Like the deployed site** (PowerShell):

```
$env:DEBUG = "False"
python manage.py collectstatic --no-input
python manage.py test
Remove-Item Env:DEBUG
```

## 7. API documentation

Every URL of the site is described in [openapi.yaml](openapi.yaml), shown with Swagger UI at `/api/docs/` (locally and on the deployed site). "Try it out" works for GET requests, e.g. `/crafts/map-data/?q=kilim`. A test checks that every URL of the site is in the file.

Three usage scenarios (commenting, saving to a collection, appreciating) with step-by-step cURL commands, including logging in with the CSRF token, and their JSON responses are in [API.md](API.md). They run against the deployed site or, with `SITE=http://localhost:8000`, against Docker.

## 8. Trying the main features

A short path through the site with the sample data (locally or on the deployed site):

1. Home: the map with clustered pins; zoom into Anatolia and press **Search this area**.
2. Search `wood` in the header: the bağlama is found through its spruce soundboard ("Matched in part: …"); the **People** tab finds contributors.
3. The Anatolian kilim: date made "20th century", measurements, popovers on techniques, tools and materials, stories, comments, related crafts.
4. Log in as `sample-zeynep`: **Feed**, **My collections**, follow a craft, appreciate a craft, save one to "Blue and white".
5. Log in as staff: in the admin, the "Needs attention" box, hide the spam comments, ban `sample-craftsoutlet`; then log in as it to see the suspended page and send a message to the moderators.

## 9. Deployment

The site runs on Render's free plan (TD-10), from `render.yaml` (a Blueprint): a web service with Python 3.13 and gunicorn, and a PostgreSQL database. Render runs `build.sh` on every push to `main`: install, `collectstatic`, `migrate`, `load_sample_data`, `load_sample_data --update`, `rebuild_search`. The Docker image is for running the site locally; Render doesn't use it.

The full steps are in the [README](../README.md#deployment): creating the Blueprint, `SECRET_KEY` (typed into the Render dashboard, never into the repository), the environment variables, making the staff account from your own computer against the database's external address (free services have no shell), and starting over when the free database expires after 30 days.

## 10. Troubleshooting

These are problems we actually ran into during the project.

| Problem | Cause | Fix |
| --- | --- | --- |
| `docker compose up` stops with `Bind for 0.0.0.0:8000 failed: port is already allocated` | Another container or program uses port 8000 | `docker ps --format "table {{.Names}}\t{{.Ports}}"` shows which container has `0.0.0.0:8000`; stop it with `docker stop <name>`, then `docker compose down` and `docker compose up --build`. Not a container: stop the program (often a `runserver` left open) |
| `docker compose up` fails with port 5432 already in use | A PostgreSQL installed on the computer, or another project's database container | Stop it, or change the left side of `"5432:5432"` and the port in `DATABASE_URL` |
| The terminal seems stuck after `Listening at: http://0.0.0.0:8000` | Nothing is wrong: the site is running in the foreground | Open <http://localhost:8000>; use a second terminal for other commands, `Ctrl+C` to stop |
| Photos are missing on some crafts | The crafts were loaded by the other setup (A or B), which keeps photos elsewhere (section 4.3) | `docker compose down -v` and start again; or, for B only, `MEDIA_STORAGE` from a deployment command still set in the terminal: close it and open a new one |
| The demo accounts can't log in | Sample accounts are loaded without a password, and emptying the database (`docker compose down -v`) loads them again without one | Set their passwords in the admin (section 3.2) |
| `.venv\Scripts\activate` says running scripts is disabled | PowerShell's execution policy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again |
| `ModuleNotFoundError: No module named 'whitenoise'` (or another package) although `pip install` ran | `pip` belonged to another Python, not the virtual environment | Activate the venv and run `python -m pip install -r requirements.txt`; check with `python -c "import sys; print(sys.prefix)"` that it shows `.venv` |
| `SECRET_KEY is not set. Copy .env.example to .env` | No `.env` file in the development setup | Section 4.2 |
| `runserver` says port 8000 is already in use | The Docker `web` container is running | `docker compose stop web`, and start the database alone with `docker compose up -d db` |
| `gunicorn` fails on Windows (`No module named 'fcntl'`) | gunicorn only runs on Linux and macOS | Use `runserver` locally; gunicorn runs in Docker and on Render |
| `$'\r': command not found` from `build.sh` or `docker/entrypoint.sh` | The shell script was saved with Windows line endings | `.gitattributes` keeps `*.sh` and the `Dockerfile` with LF; if an editor changed them, convert them back to LF |
| Errors installing packages with Python 3.14 | The project is pinned to 3.13 (`.python-version`) | Install Python 3.13 and create the venv with it (`py -3.13 -m venv .venv`) |
| The deployed site takes a minute to open | The free web service sleeps after 15 minutes without visitors | Wait; open it a minute before a demonstration |
| The deployed site shows a database error after about 30 days | The free Render database expired | See "When the database expires" in the [README](../README.md#when-the-database-expires) |
| The map shows no tiles | No internet, or the browser blocks OpenStreetMap | The site sends `Referrer-Policy: strict-origin-when-cross-origin`, which OpenStreetMap needs; check the connection |
