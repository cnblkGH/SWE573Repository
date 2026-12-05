# Individual contributions

Indigenous Crafts Showcase, milestone review (`main` after #40). Repository: <https://github.com/cnblkGH/SWE573Repository>. Deployed site: <https://indigenous-crafts-uhi6.onrender.com>.

I worked on this project alone, as **cnblkGH**, from 28 September to 1 December 2026. All 37 issues (#5 to #40, #33 folded into #34), every branch, commit and merge, the deployment and the unit tests are done by me. The issues and their acceptance criteria were written in an issues document; each one was built on its own branch (`<number>-<name>`) and merged into `main` with `--no-ff`. Where an AI assistant helped, and how much, is in [AI_USAGE.md](AI_USAGE.md).

## Timeline

| When | Issues | What I did |
| --- | --- | --- |
| 28 Sep to 19 Oct | #5 to #8 | Settled the idea (a map of handmade crafts, each one a real item), analysed five existing sites, interviewed four people, wrote the first requirements, set up the Django project |
| 20 Oct to 19 Nov | #9 to #14, #16 | Use cases and user stories, data model and ER diagram, architecture and TD-01 to TD-08, wireframes, PostgreSQL with settings from `.env`, the milestone 1 document |
| 19 to 22 Nov | #15, #17 to #21 | The models with their constraints (crafts, parts, attributes, colours, stories, reports), the base template and style guide, the craft page |
| 23 to 25 Nov | #22 to #24 | The clustered map and its JSON view, search and filters shared by the list and the map, accounts |
| 26 to 28 Nov | #25 to #30 | The craft form with photos and its extras, stories, reporting and moderation, category review, photo storage in the database |
| 29 to 30 Nov | #31, #35, #32 | Sample data with licensed photos, error pages, deployment to Render |
| 30 Nov | #34 | Docker image, API documentation, coverage, the final documents |
| 1 Dec | #36 to #40 | Demo preparation: contributors shown by name, 10 more sample crafts with licensed photos, merging materials and the site name in the admin, the welcome section, "Remove photo", the report list link |
| 5 Dec | – | Planned the final milestone from the demo feedback (#41 to #57), wrote the milestone review, updated the SRS and the other deliverables |

## What I built

- **The data model.** Ten models (Django's user aside) with the rules in the database where possible: names unique in any case, one story per user per craft, a report about exactly one craft or story, at most one open report per user per item, coordinates in range. Two rules live in one place each: `public_location()` (what location may be shown) and `visible_to()` (who can see hidden content).
- **The pages.** Home with the map, the list with filters and pagination, the craft page, the craft form with four formsets and a location picker, story and report pages, account pages, error pages. All server-rendered with Bootstrap, keyboard usable, with an error summary that screen readers announce.
- **Moderation.** Report pages for crafts and stories, and admin actions to hide, unhide, delete or dismiss, each closing every open report on the item; category review with approve, merge and reject; merging duplicate materials.
- **Storage and deployment.** A storage class that keeps photos in PostgreSQL (TD-08), the Render Blueprint with HTTPS settings (TD-10), and a Docker image that runs the whole site with one command (TD-11).
- **Tests.** 365 automated tests, added issue by issue for each acceptance criterion, including query counts, `DEBUG=False` runs and a check that every URL is in the API documentation.
- **Documents.** Everything in `Documents/` and `deliverables/`, the README, the photo credits and the AI log.

## A request through the system: region-only locations

The feature I'd use to explain the project is the region-only location (FR-15, NFR-06), because it crosses the model, the form, the page, the map and the JSON.

When a contributor picks "Region or city only" in the craft form, the exact point is still stored. `Craft.public_location()` is the only code that decides what leaves the server: for region-only crafts it rounds the point to one decimal (about 10 km) and adds the region name. The craft page draws a circle instead of a pin, and the map data uses the same method, so the exact coordinates are in neither the HTML nor the JSON. Tests check that the exact values never appear in the response (`PublicLocationTests`, `test_region_only_never_shows_the_exact_point`, `test_region_only_is_rounded_and_never_exact`).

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

I added the view (`craft_map_data` in `craft1/views.py`, #22), the shared filters (`craft1/filters.py`, #23), the model method (#15) and the map script that draws the circle or the pin. Every endpoint is described in [openapi.yaml](openapi.yaml).

## Problems I had to solve

| Problem | What I decided | Issue |
| --- | --- | --- |
| A craft made of several materials (a knife: steel blade, walnut handle) didn't fit one material list | Parts with their own materials, and a material filter that also looks inside parts | #17, #23 |
| The free host wipes uploaded files on every deploy | Photos stored in the database through my own storage class, resized to 1600 px to keep it small | #30 |
| Tests passed, but a hidden story was still visible | Found by my manual check; fixed and added a test with a hidden story | #21 |
| Form errors never showed: the browser's own check stopped the form first | `novalidate` on every form, so the server shows all errors in one summary | #25 |
| Sample photos had to be really free to use | Only CC0, public domain, CC BY and CC BY-SA from Wikimedia Commons, credited under each photo; three crafts dropped because no licence could be verified | #31 |
| Which free host, when every plan has a catch | Render alone, accepting a database that expires after 30 days; the sample data reloads itself on a new database | #32 |
| The manual checks of the error pages couldn't be done before deploying | Moved to #32 and done on the live site | #35, #32 |
| Making the site work well on phones would have taken the time the features needed | Dropped NFR-01 and recorded it in the SRS | #34 |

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
| #40 Report list link | `6d47733` | | |

#34 was committed directly to `main` (`755382b`). The milestone 1 documents (#5 to #12, #16) were committed directly to `main` before I started using branches.
