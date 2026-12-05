# Installation

Project: **Indigenous Crafts Showcase**, milestone review (`main` after #40)

There are two ways to run the site on your own computer:

- **A. With Docker only:** the whole site (app and database) in containers. The quickest way to try it; nothing else to install.
- **B. For development:** the app in a Python virtual environment, the database in Docker. Needed to run the tests and to change the code.

The deployed site needs neither: <https://indigenous-crafts-uhi6.onrender.com>. How it is deployed is in section 8.

## 1. System requirements

| | A. Docker only | B. Development |
| --- | --- | --- |
| Operating system | Windows 10/11, macOS or Linux | Windows 10/11, macOS or Linux (the commands below are for Windows PowerShell, with the macOS / Linux version where it differs) |
| Docker | Docker Desktop (Windows: with WSL 2) or Docker Engine with Compose v2 | Same, for the database only; or your own PostgreSQL 17 |
| Python | Not needed | **Python 3.13** (the version used for development, tests and the deployment) |
| Git | To clone the repository | To clone the repository |
| Free ports | 8000 (site), 5432 (database) | 8000, 5432 |
| Disk | About 1.5 GB for the images | About 1 GB for the database image and the virtual environment |
| Internet | For building the image, and in the browser for the map tiles, Bootstrap, Leaflet and Swagger UI (loaded from CDNs) | Same |

The site was built and tested for desktop browsers (NFR-01 was dropped).

## 2. Get the code

```
git clone https://github.com/cnblkGH/SWE573Repository.git
cd SWE573Repository
```

## 3. A. Run everything with Docker

```
docker compose up --build
```

The first build takes a few minutes. The log then shows the migrations, the sample data being loaded (`Added 23 crafts, …`) and gunicorn starting:

```
web-1  | Listening at: http://0.0.0.0:8000
```

Open <http://localhost:8000>. You should see the welcome section and the map with the 23 sample crafts. The API documentation is at <http://localhost:8000/api/docs/>.

What the containers do:

- `db`: PostgreSQL 17, with the data in the Docker volume `pgdata`.
- `web`: the app built from the `Dockerfile` (Python 3.13, gunicorn). On every start it runs `migrate` and `load_sample_data` (which adds nothing the second time). It runs like the deployed site: `DEBUG=False`, static files through WhiteNoise, photos stored in the database.
- No `SECRET_KEY` is needed: a random one is made on every start, so logins end when the container restarts. To keep them, add `SECRET_KEY: <your key>` under `web` → `environment` in `docker-compose.yml` (on your computer only, don't commit it).

**An admin account:** while the site is running, in a second terminal:

```
docker compose run --rm web python manage.py createsuperuser
```

Then log in at <http://localhost:8000/admin/> (the page is titled "Indigenous Crafts Showcase Administration").

**Stop and start again:**

| Command | What it does |
| --- | --- |
| `Ctrl+C`, or `docker compose stop` | Stops the containers; the data stays |
| `docker compose up` | Starts them again (add `--build` after changing the code) |
| `docker compose down` | Removes the containers; the data stays in the volume |
| `docker compose down -v` | Removes the containers **and the database**; the next start loads the sample data again |

## 4. B. Development setup

### 4.1 Install

```
python -m venv .venv
.venv\Scripts\activate                  # macOS / Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Use `python -m pip`, not `pip`: it makes sure the packages go into the virtual environment (see section 9). The prompt shows `(.venv)` while it is active.

### 4.2 Settings

```
copy .env.example .env                  # macOS / Linux: cp .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Put the printed key into `.env` as `SECRET_KEY=…`. The other values in `.env.example` already match the Docker database. Never commit `.env`.

| Variable | Development value | What it's for |
| --- | --- | --- |
| `SECRET_KEY` | your own key | signing sessions; the site doesn't start without it |
| `DEBUG` | `True` | Django's detailed error pages; never on in production |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | which addresses the site answers on |
| `DATABASE_URL` | `postgres://crafts:crafts@localhost:5432/crafts` | the database (TD-03) |
| `MEDIA_STORAGE` | `filesystem` | photos in the `media/` folder; `database` stores them in the database like the deployed site (TD-08) |

The server-only variables (`HTTPS_ONLY`, `SECURE_HSTS_SECONDS`, `CSRF_TRUSTED_ORIGINS`, `WEB_CONCURRENCY`) are explained in the [README](../README.md#environment-variables); leave them out locally.

### 4.3 Database and first start

```
docker compose up -d db
python manage.py migrate
python manage.py load_sample_data
python manage.py createsuperuser
python manage.py runserver
```

Start **only `db`**: `docker compose up -d` without `db` also starts the `web` container, which takes port 8000 from `runserver`.

Open <http://127.0.0.1:8000>; the admin is at <http://127.0.0.1:8000/admin/>.

With your own PostgreSQL instead of Docker, create a database and a user and change `DATABASE_URL` in `.env`.

## 5. Sample data

`python manage.py load_sample_data` adds 23 crafts from 13 countries, with 25 freely licensed photos (credited in [CREDITS.md](../CREDITS.md)), 9 sample contributors with names, stories, two reports and a category suggestion. If a sample contributor already exists without a usable password, its name is updated. Running it again adds nothing. Options:

| Option | What it does |
| --- | --- |
| `--remove` | Removes everything it added, and nothing else |
| `--without-photos` | Loads the crafts without photos |
| `--write-credits` | Writes `CREDITS.md` from the photo credits in `crafts.json` |

Nobody can log in as the sample contributors (`sample-…`); they have no usable password.

## 6. Running the tests

In the development setup (section 4), with the database running:

```
python manage.py test
```

The tests create their own empty test database (the `crafts` user is allowed to), so your data isn't touched. Expected: `Ran 365 tests` and `OK`.

**Verbose output and coverage**, saved as the files in [test-results/](test-results/). In PowerShell, run them through `cmd` so the files are plain UTF-8 text:

```
cmd /c "set PYTHONUTF8=1&& python manage.py test -v 2 > deliverables\test-results\unit-tests.txt 2>&1"
cmd /c "set PYTHONUTF8=1&& coverage run manage.py test > nul 2>&1 && coverage report > deliverables\test-results\coverage.txt"
```

macOS / Linux:

```
python manage.py test -v 2 > deliverables/test-results/unit-tests.txt 2>&1
coverage run manage.py test > /dev/null 2>&1 && coverage report > deliverables/test-results/coverage.txt
```

`coverage report` measures only the project's own code: `.coveragerc` leaves out the virtual environment, migrations and the tests themselves. `coverage html` makes a browsable report in `htmlcov/`.

**Like the deployed site:**

```
$env:DEBUG = "False"
python manage.py collectstatic --no-input
python manage.py test
Remove-Item Env:DEBUG
```

## 7. API documentation

The site's endpoints are described in [openapi.yaml](openapi.yaml), shown with Swagger UI at `/api/docs/` (locally and on the deployed site). "Try it out" works for GET requests, e.g. `/crafts/map-data/`.

## 8. Deployment

The site runs on Render's free plan (TD-10), from `render.yaml` (a Blueprint): a web service with Python 3.13 and gunicorn, and a PostgreSQL database. Render runs `build.sh` (install, `collectstatic`, `migrate`, `load_sample_data`) on every push to `main`. The Docker image is for running the site locally; Render doesn't use it.

The full steps are in the [README](../README.md#deployment): creating the Blueprint, the `SECRET_KEY` (typed into the Render dashboard, never into the repository), the environment variables, making the staff account from your own computer against the database's external address (free services have no shell), and starting over when the free database expires after 30 days.

## 9. Troubleshooting

These are problems we actually ran into during the project.

| Problem | Cause | Fix |
| --- | --- | --- |
| `.venv\Scripts\activate` says running scripts is disabled | PowerShell's execution policy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again |
| `ModuleNotFoundError: No module named 'whitenoise'` (or another package) although `pip install` ran | `pip` belonged to another Python, not the virtual environment | Activate the venv and run `python -m pip install -r requirements.txt`; check with `python -c "import sys; print(sys.prefix)"` that it shows `.venv` |
| `SECRET_KEY is not set. Copy .env.example to .env` | No `.env` file | Section 4.2 |
| `runserver` says port 8000 is already in use | The Docker `web` container is running | `docker compose stop web`, and start the database alone with `docker compose up -d db` |
| `docker compose up` fails with port 5432 already in use | A PostgreSQL installed on the computer | Stop that service, or change the left side of `"5432:5432"` and the port in `DATABASE_URL` |
| Photos give 404 locally, or the local site shows other data | `DATABASE_URL` or `MEDIA_STORAGE` from a deployment command is still set in the terminal | Close the terminal and open a new one, or `Remove-Item Env:DATABASE_URL`, `Remove-Item Env:MEDIA_STORAGE` |
| `gunicorn` fails on Windows (`No module named 'fcntl'`) | gunicorn only runs on Linux and macOS | Use `runserver` locally; gunicorn runs in Docker and on Render |
| `$'\r': command not found` from `build.sh` or `docker/entrypoint.sh` | The shell script was saved with Windows line endings | `.gitattributes` keeps `*.sh` and the `Dockerfile` with LF; if an editor changed them, convert them back to LF |
| Errors installing packages with Python 3.14 | The project is pinned to 3.13 (`.python-version`) | Install Python 3.13 and create the venv with it (`py -3.13 -m venv .venv`) |
| The deployed site takes a minute to open | The free web service sleeps after 15 minutes without visitors | Wait; open it a minute before a demonstration |
| The deployed site shows a database error after about 30 days | The free Render database expired | See "When the database expires" in the [README](../README.md#when-the-database-expires) |
| The map shows no tiles | No internet, or the browser blocks OpenStreetMap | The site sends `Referrer-Policy: strict-origin-when-cross-origin`, which OpenStreetMap needs; check the connection |
