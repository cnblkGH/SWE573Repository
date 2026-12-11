# API documentation and usage scenarios

Indigenous Crafts Showcase, v0.9 pre-release (`main`, 6 December 2026).

## 1. Live documentation

| | |
| --- | --- |
| Swagger UI (live) | <https://indigenous-crafts-uhi6.onrender.com/api/docs/> |
| OpenAPI file (live) | <https://indigenous-crafts-uhi6.onrender.com/api/openapi.yaml> |
| OpenAPI file (repository) | [openapi.yaml](openapi.yaml), version 1.4.0 |

The documentation covers all 37 URLs of the final release, with their methods, parameters, form fields, status codes and examples; a test (`config/test_api_docs.py`) fails if a URL of the site is missing from it or a documented path doesn't exist. It is consistent with the final [SRS](SRS.md): every requirement that has an endpoint (FR-01 to FR-49) is reachable through the documented paths.

**Deprecated endpoints:** none. No endpoint was removed after the MVP. Two forms changed fields: in `POST /crafts/add/` and `POST /crafts/{pk}/edit/`, `technique` and `tools` became `technique_names` and `tool_names` (#46), and `year_made` became `year_precision`, `year_from`, `year_to` and `century` (#45). The old fields are not accepted any more and are not in the documentation.

The site is server-rendered (TD-02): most endpoints return HTML pages. The map data (`GET /crafts/map-data/`) returns JSON, and four actions added after the MVP return JSON when the request asks for it with `Accept: application/json`:

| Endpoint | What it does | Added in |
| --- | --- | --- |
| `POST /crafts/{pk}/comments/` | Comment on a craft | #49 (FR-18) |
| `POST /crafts/{pk}/save/` | Save a craft to one of your collections, or to a new one | #53 (FR-45) |
| `POST /crafts/{pk}/appreciate/` | Appreciate a craft | #51 (FR-19) |
| `POST /crafts/{pk}/unappreciate/` | Take the appreciation back | #51 (FR-19) |

Without the header they behave as in the browser (a redirect back to the craft page). Not logged in, they answer `403` with `{"error": "Log in to do this."}` and change nothing. The three scenarios below use these endpoints.

### Trying them in Swagger UI

"Try it out" works for GET and POST, so the scenarios can also be run from the documentation page, without a terminal:

1. Log in on the site at <https://indigenous-crafts-uhi6.onrender.com/accounts/login/>, in the same browser.
2. Open <https://indigenous-crafts-uhi6.onrender.com/api/docs/> and expand, for example, `POST /crafts/{pk}/appreciate/` (under People).
3. Press **Try it out**, enter `5` in `pk` (the Kente cloth), leave `csrfmiddlewaretoken` empty and press **Execute**.
4. The **Server response** shows `200` and the JSON answer. The page sends your session cookie, the CSRF token (`X-CSRFToken`) and `Accept: application/json` for you.

Without logging in, step 3 answers `403` with `{"error": "Log in to do this."}`. POST requests change the live data, as on the site. The **Authorize** button doesn't log you in: browsers don't let a page set the session cookie, so logging in on the site is what counts. The other POST endpoints (adding a craft, reporting, following) can be executed too, but answer as for a browser: the page a redirect leads to, as HTML.

## 2. Before the scenarios: what you need

1. **A shell with `curl` and `awk`:** the terminal on macOS or Linux; on Windows, **Git Bash** (installed with Git for Windows) or WSL. Windows PowerShell's `curl` is a different program and won't run these commands.
2. **An account on the site.** Register one at <https://indigenous-crafts-uhi6.onrender.com/accounts/register/> (username, email, password). Any normal account works. The scenarios add a real comment, a collection and an appreciation to that account; section 5 says how to remove them.
3. **The site awake.** Open <https://indigenous-crafts-uhi6.onrender.com/> in a browser first: the free host sleeps after 15 minutes and the first request takes about a minute.

Every command below is run in the same terminal window, in order. Copy each block as a whole.

## 3. Log in (once, before the scenarios)

Changes need a session cookie and a CSRF token, like a browser has. These commands keep both in a file `cookies.txt` in the current folder.

```
SITE=https://indigenous-crafts-uhi6.onrender.com
USERNAME='your-username'
PASSWORD='your-password'
```

Put your own username and password between the quotes. Then:

```
curl -s -c cookies.txt "$SITE/accounts/login/" -o /dev/null
CSRF=$(awk '$6 == "csrftoken" {print $7}' cookies.txt)

curl -s -b cookies.txt -c cookies.txt \
  -H "Referer: $SITE/accounts/login/" \
  --data-urlencode "csrfmiddlewaretoken=$CSRF" \
  --data-urlencode "username=$USERNAME" \
  --data-urlencode "password=$PASSWORD" \
  -o /dev/null -w "%{http_code} %{redirect_url}\n" \
  "$SITE/accounts/login/"

CSRF=$(awk '$6 == "csrftoken" {print $7}' cookies.txt)
```

Expected output of the second command: `302 https://indigenous-crafts-uhi6.onrender.com/` (logged in, redirected to the home page). `200` means the username or password was wrong: fix them and run the block again. The last line reads the new CSRF token, which Django changes at login.

Each scenario sends:

- `-b cookies.txt`: the session cookie, so the site knows who you are;
- `-H "X-CSRFToken: $CSRF"`: the CSRF token (instead of the form field a browser sends);
- `-H "Referer: …"`: required by Django for changes over HTTPS;
- `-H "Accept: application/json"`: asks for the JSON answer instead of a redirect.

The responses are printed as indented JSON.

## 4. Scenarios

### Scenario 1: ask a question under a craft (comments, #49)

**Endpoint:** `POST /crafts/{pk}/comments/`

A visitor reading about the Anatolian kilim (craft 1) asks how its border is woven, as a comment that the contributor is notified about in their activity.

```
curl -s -X POST "$SITE/crafts/1/comments/" \
  -b cookies.txt \
  -H "Accept: application/json" \
  -H "X-CSRFToken: $CSRF" \
  -H "Referer: $SITE/crafts/1/" \
  --data-urlencode "text=Is the border woven on the same warp as the field, or added afterwards?"
```

Response, `201 Created` (your id, date and name will differ):

```json
{
  "comment": {
    "id": 16,
    "url": "/crafts/1/#comment-16",
    "text": "Is the border woven on the same warp as the field, or added afterwards?",
    "created_at": "2026-12-07T10:15:42+00:00",
    "author": {
      "username": "reviewer",
      "name": "reviewer",
      "url": "/users/reviewer/"
    }
  },
  "craft": {
    "id": 1,
    "name": "Anatolian kilim",
    "url": "/crafts/1/"
  },
  "comments_on_craft": 6
}
```

What happens behind it: the text is checked (1 to 1000 characters, not only spaces), the comment is saved, and the craft's contributor (Aylin Demir) gets a "New comment" event in their activity. The comment appears at `$SITE/crafts/1/#comments`. An empty text returns `400` with `{"errors": {"text": ["This field is required."]}}`; a hidden or unknown craft returns `404`.

### Scenario 2: start a lesson collection (collections, #53)

**Endpoint:** `POST /crafts/{pk}/save/`

A teacher preparing a lesson on weaving saves the kilim into a new private collection, created by the same request.

```
curl -s -X POST "$SITE/crafts/1/save/" \
  -b cookies.txt \
  -H "Accept: application/json" \
  -H "X-CSRFToken: $CSRF" \
  -H "Referer: $SITE/crafts/1/" \
  --data-urlencode "new_name=Lesson: weaving"
```

Response, `201 Created` (truncated after 20 lines, structure kept):

```json
{
  "craft": {
    "id": 1,
    "name": "Anatolian kilim",
    "url": "/crafts/1/"
  },
  "added": true,
  "collection": {
    "id": 6,
    "name": "Lesson: weaving",
    "public": false,
    "created": true,
    "url": "/collections/6/",
    "crafts": [
      {
        "id": 1,
        "name": "Anatolian kilim",
        "url": "/crafts/1/"
      }
    ]
  …
}
```

What happens behind it: since you have no collection of that name (in any case), it is created as private and the kilim added. Run the same command with `/crafts/10/` (the suzani) instead of `/crafts/1/`: the existing collection is reused (`"created": false`) and `crafts` lists both, newest first. Saving the same craft again returns `200` with `"added": false`. Sending neither or both of `collection` and `new_name` returns `400` with `{"errors": {"__all__": ["…"]}}`. The collection is at `$SITE/collections/<id>/` and only you can see it.

### Scenario 3: appreciate a craft (appreciations, #51)

**Endpoint:** `POST /crafts/{pk}/appreciate/`

A visitor who likes the Kente cloth (craft 5) appreciates it, once, instead of rating it with stars.

```
curl -s -X POST "$SITE/crafts/5/appreciate/" \
  -b cookies.txt \
  -H "Accept: application/json" \
  -H "X-CSRFToken: $CSRF" \
  -H "Referer: $SITE/crafts/5/"
```

Response, `200 OK` (the count depends on who appreciated it before you):

```json
{
  "craft": {
    "id": 5,
    "name": "Kente cloth",
    "url": "/crafts/5/"
  },
  "appreciated": true,
  "appreciations": 3
}
```

What happens behind it: one appreciation per user and craft is stored (a database constraint); the craft's contributor gets an "Appreciated" event the first time. Running the command again changes nothing and returns the same count. Appreciating a craft you added yourself returns `403` with `{"error": "You can't appreciate your own craft."}`. `POST /crafts/5/unappreciate/` with the same headers takes it back and returns `"appreciated": false`.

## 5. Afterwards

- Remove what the scenarios added, in the browser while logged in with the same account: the comment with "Delete" under it on the kilim's page; the collection with "Delete the collection" on its page (`/collections/<id>/`); the appreciation by pressing the "Appreciated" button on the Kente cloth's page.
- Delete the cookie file: `rm cookies.txt`.

## 6. Running the scenarios locally

The same commands work against your own copy (Docker, [Installation.md](Installation.md) section 3): set `SITE=http://localhost:8000` and register an account at <http://localhost:8000/accounts/register/>. The three crafts used (the kilim 1, the suzani 10, the Kente cloth 5) have the same ids locally as on the deployed site, so the commands work unchanged.
