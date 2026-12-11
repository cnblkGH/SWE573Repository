# Individual contributions

Indigenous Crafts Showcase, final code submission (`main`, 6 December 2026). Repository: <https://github.com/cnblkGH/SWE573Repository>. Deployed site: <https://indigenous-crafts-uhi6.onrender.com>.

I worked on this project alone, as **cnblkGH**, from 28 September to 11 December 2026. All the issues (#5 to #57, #33 folded into #34), every branch, commit and merge, the deployment, the sample data and the unit tests are done by me. The issues and their acceptance criteria were written in an issues document; each one was built on its own branch and merged into `main` with `--no-ff`. Where an AI assistant helped, and how much, is in [AI_USAGE.md](AI_USAGE.md).

## Timeline

| When | Issues | What I did |
| --- | --- | --- |
| 28 Sep to 19 Oct | #5 to #8 | Settled the idea (a map of handmade crafts, each one a real item), analysed five existing sites, interviewed four people, wrote the first requirements, set up the Django project |
| 20 Oct to 19 Nov | #9 to #14, #16 | Use cases and user stories, data model and ER diagram, architecture and TD-01 to TD-08, wireframes, PostgreSQL with settings from `.env`, the milestone 1 document |
| 19 to 22 Nov | #15, #17 to #21 | The models with their constraints (crafts, parts, attributes, colours, stories, reports), the base template and style guide, the craft page |
| 23 to 25 Nov | #22 to #24 | The clustered map and its JSON view, search and filters shared by the list and the map, accounts |
| 26 to 28 Nov | #25 to #30 | The craft form with photos and its extras, stories, reporting and moderation, category review, photo storage in the database |
| 29 to 30 Nov | #31, #35, #32 | Sample data with licensed photos, error pages, deployment to Render |
| 30 Nov | #34 | Docker image, API documentation, coverage, the release documents |
| 1 Dec | #36 to #40 | Demo preparation: contributors shown by name, 10 more sample crafts with licensed photos, merging materials and the site name in the admin, the welcome section, "Remove photo", the report list link. **MVP presentation** |
| 2 to 5 Dec | – | Sorted the class's feedback into a plan for the final milestone (#41 to #57, with acceptance criteria), wrote the MVP milestone review, updated the SRS and the other deliverables |
| 6 Dec | #41 to #57 | Built, tested and merged the final milestone: sample data fixes, search across the whole page, typed filter lists, measurements, date made, techniques and tools with a glossary and material groups, profiles and People search, following and the feed, comments, following crafts, appreciations, activity, collections, related crafts, map-area search, the themed admin, banning users; visual touch-ups (brown buttons, the map in the site's colours) |
| 6 Dec | – | Full test run (616 tests) and the fixes it called for, the API documentation brought up to date, the final sample data (dates, longer stories, comments, follows, collections, two demo accounts), JSON answers for three actions and the API usage scenarios, these documents. **Final code submission** |
| 8 Dec | – | **Final presentation**: a 10-minute scenario on the deployed site |
| 8 to 11 Dec | #58 | After the code freeze, with the instructor's permission: POST requests from the API documentation (Swagger "Try it out" with the CSRF token, JSON answer for visitors who aren't logged in), 18 more tests; a fix for Swagger's prefilled CSRF field; the live database recreated after renamed sample accounts duplicated the sample crafts; the final test run (634 tests) |
| 11 Dec | – | **Final report submission** |

## What I built

- **The data model.** 22 models (Django's user aside) in four apps, with the rules in the database where possible: names unique in any case, one story per user per craft, a report about exactly one craft, story or comment, at most one open report per user per item, one measurement per kind, a year range in order, a material not a kind of itself, following not yourself, appreciating and following once, a craft once per collection, coordinates in range. A few rules live in one place each: `public_point()` / `public_location()` (what location may be shown), `visible_to()` (who can see hidden content), `search.py` (what a craft is found by), `feed.py`, `related.py`, `activity.py` and `bans.py`.
- **The pages.** Home with the map and "Search this area", the list with filters, search tabs and pagination, the craft page, the craft form with five formsets and a location picker, profiles, the feed, collections, the glossary, story, comment and report pages, account pages, the suspended page, error pages. All server-rendered with Bootstrap, keyboard usable, with an error summary that screen readers announce.
- **Search.** PostgreSQL full-text search over everything on a craft page, with weights, accents removed, typo matching on the name, "Matched in …" for each result, kept current by signals; People search with `unaccent`.
- **Community.** Following people and crafts, a feed built from one union query, comments, appreciations, collections, activity for owners, related crafts.
- **Moderation.** Report pages for crafts, stories and comments, and admin actions to hide, unhide, delete or dismiss, each closing every open report on the item; category review; merging duplicate materials, techniques and tools; material groups; banning users with messages to the moderators; the admin in the site's colours with a "Needs attention" box.
- **Storage and deployment.** A storage class that keeps photos in PostgreSQL (TD-08), the Render Blueprint with HTTPS settings (TD-10), and a Docker image that runs the whole site with one command (TD-11).
- **Sample data.** 23 crafts with 25 licensed photos and a loader that validates everything before loading, updates what is already loaded and removes only what it added; for the final presentation, dated history, personal stories, comments, follows, appreciations, collections and two demo accounts whose password stays out of the repository.
- **Tests.** 634 automated tests (93% coverage), added issue by issue for each acceptance criterion, including query counts, data migrations, contrast checks, `DEBUG=False` runs and a check that every URL is in the API documentation.
- **Documents.** Everything in `Documents/` and `deliverables/`, the README, the photo credits and the AI log.

## A request through the system: region-only locations

The feature I'd use to explain the project is the region-only location (FR-15, NFR-06), because it crosses the model, the form, the page, the map, the JSON and, since #55, the map-area search.

When a contributor picks "Region or city only" in the craft form, the exact point is still stored. `public_point()` is the only code that decides what location may leave the server: for region-only crafts it rounds the point to one decimal (about 10 km). It is stored on every save as `public_latitude` / `public_longitude`, and `Craft.public_location()` adds the region name. The craft page draws a circle instead of a pin, and the map data uses the same method, so the exact coordinates are in neither the HTML nor the JSON. The "Search this area" filter only compares the stored public point, so drawing a tiny area around a guess can't find the exact point either. Tests check that the exact values never appear in the response and are never used by the area filter (`PublicLocationTests`, `test_region_only_never_shows_the_exact_point`, `test_region_only_is_rounded_and_never_exact`, `test_the_exact_point_of_a_region_craft_is_never_used`).

The map's JSON endpoint on the deployed site, for the sample kilim (stored with its exact point near Van):

```
GET https://indigenous-crafts-uhi6.onrender.com/crafts/map-data/?q=kilim
```

```json
{
  "crafts": [
    {
      "id": 1,
      "name": "Anatolian kilim",
      "url": "/crafts/1/",
      "category": "Textiles",
      "country": "Türkiye",
      "photo": "/media/crafts/1/d5b7ed2f3ace45edac5d1e0d955bffcb.jpg",
      "photo_alt": "A kilim with rows of red, dark blue and cream stepped diamonds inside a patterned border",
      "location": {
        "latitude": 38.5,
        "longitude": 43.4,
        "precision": "region",
        "region_name": "Van, Eastern Anatolia"
      }
    }
  ]
}
```

I added the view (`craft_map_data` in `craft1/views.py`, #22), the shared filters (`craft1/filters.py`, #23, with the area in #55), the model methods (#15, #55) and the map script that draws the circle or the pin. Every endpoint is described in [openapi.yaml](openapi.yaml).

## Problems I had to solve

| Problem | What I decided | Issue |
| --- | --- | --- |
| A craft made of several materials (a knife: steel blade, walnut handle) didn't fit one material list | Parts with their own materials, and a material filter that also looks inside parts | #17, #23 |
| The free host wipes uploaded files on every deploy | Photos stored in the database through my own storage class, resized to 1600 px to keep it small | #30 |
| Tests passed, but a hidden story was still visible | Found by my manual check; fixed and added a test with a hidden story | #21 |
| Form errors never showed: the browser's own check stopped the form first | `novalidate` on every form, so the server shows all errors in one summary | #25 |
| Sample photos had to be really free to use | Only CC0, public domain, CC BY and CC BY-SA from Wikimedia Commons, credited under each photo; three crafts dropped because no licence could be verified | #31 |
| Which free host, when every plan has a catch | Render alone, accepting a database that expires after 30 days; the sample data reloads itself on a new database | #32 |
| Making the site work well on phones would have taken the time the features needed | Dropped NFR-01 and recorded it in the SRS | #34 |
| Searching a dozen fields and tables for every word would be slow and miss accents and typos | One weighted search text per craft, rebuilt by signals when anything in it changes, accents removed in Python so the index and the query match | #42 |
| Turning free-text techniques and tools into shared lists without losing existing data | A three-step migration: add the models, split the old text into entries (the same name in another case becomes one entry), remove the old fields | #46 |
| "Wood" should find spruce and birch | Material groups, one level only, enforced in `clean()` and a constraint; the filter and the search include the kinds | #46 |
| A feed over four kinds of content without a query per item | One `UNION ALL` of (id, date, kind) rows, ordered and paged in the database; only the page's items loaded | #48, #50 |
| Searching the map area could narrow down a region-only craft's real location | The area filter uses only the stored public point | #55 |
| A banned user had to be told why, but the site sends no email | A Profile with the reason, a suspended page after a login with the right password, messages stored for the moderators | #57 |
| After a banned login, an admin logging in on the same browser still saw the suspended page | A successful login forgets the banned account, and logged-in users are sent home | #57 |
| The demo accounts needed a password, which must never be in the repository | They are loaded without one, and an admin sets their passwords; the loader still treats them as sample accounts | Sample data |

## Merges on `main`

Each issue from #13 on is one merge:

| Issue | Merge | Issue | Merge |
| --- | --- | --- | --- |
| #13 Wireframe links | `08ee87c` | #24 Accounts | `4cf7ec3` |
| #14 PostgreSQL and settings | `84ae220` | #25 Craft form | `74e5058` |
| #15 Craft models | `cc8d562` | #26 Craft form extras | `7027a1e` |
| #17 Parts and attributes | `3b332f9` | #27 Stories | `85f41f2` |
| #18 Colours | `167cff7` | #28 Reports and moderation | `50aca89` |
| #19 Stories and reports (models) | `bcf13b2` | #29 Category review | `082e7ab` |
| #20 Frontend base | `b436877` | #30 Database storage | `381d351` |
| #21 Craft page | `0233c33` | #31 Sample data | `ede1203` |
| #22 Map pins | `60bdf83` | #35 Error pages | `b53c924` |
| #23 Search and filters | `17ea83b` | #32 Deployment | `bd8990e` |
| #36 Demo data | `d07826c` | #37 Material merge, admin name | `81abf6a` |
| #38 Welcome section | `40bd277` | #39 Remove photo | `48c1c58` |
| #40 Report list link | `6d47733` | #41 Sample data fixes | `e79bffd` |
| #42 Full search | `909b6c9` | #43 Type-to-search filters | `da0fd54` |
| #44 Measurements | `147392f` | #45 Year made | `4db67ff` |
| #46 Glossary and material groups | `15e7317` | #47 Profiles and People search | `3acde71` |
| #48 Following and the feed | `0a28a32` | #49 Comments | `5d4a4f1` |
| #50 Following a craft | `8c3a2ba` | #51 Appreciate | `52565a1` |
| #52 Activity | `569a692` | #53 Collections | `c9889ba` |
| #54 Related crafts | `065f96c` | #55 Map-area search | `02b8343` |
| #56 Admin theme | `02f7b2e` | #57 Banning users | `8b52ce9` |
| #58 POST from the API docs | `7d6c229` | | |

#34 was committed directly to `main` (`755382b`), as were the follow-up fixes after the merges (`3ec4a26` filter colours, `4816559` material kinds folded in the form, `2b71ee8` the suspended filters, `d19849e` the visual touch-ups) and the final sample data (`5e85f47`). The milestone 1 documents (#5 to #12, #16) were committed directly to `main` before I started using branches.
