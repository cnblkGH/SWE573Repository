# Milestone Review – Indigenous Crafts Showcase

## Project status

The site is a working, deployed and dockerized MVP: 28 of 31 initial functional requirements are completed, and every Must requirement is documented, tested and deployed. Since the release (#34, 30 November) five more issues (#36 to #40) were merged to prepare the customer demo.

**What works**

- Visitors browse crafts on a clustered world map and in a list, search by name, and filter by country, category, material and colour. A welcome section on the home page explains the site and how to use it.
- A craft page shows photos with credits, the maker, how it was made, materials, parts with their own materials, colours, extra details, sources, the culture it comes from, and stories. Contributors are shown by name.
- Registered users add crafts with photos and a location (exact, or only the region), edit and delete their own, suggest a category, write one story per craft, report crafts and stories, and delete their account.
- Admins handle reports (hide, unhide, delete, dismiss), review category suggestions (approve, rename, merge, reject) and merge duplicate materials in the Django admin.
- The site starts with 23 sample crafts from 13 countries, with freely licensed, credited photos.

**What does not work yet, or not well enough**

- Search only matches the craft name. A material, a part or a word in the description isn't found (raised in the demo feedback).
- Size is free text ("about 40 cm across"), so it can't be compared or filtered. The year made is a single number, with no way to say "around" or "unknown".
- Tools and techniques are free text, so the same tool appears under several names and nothing can be explained or linked.
- There is no way to follow people or crafts, comment, appreciate a craft, or save crafts to a list (FR-18 and FR-19 were not built).
- A contributor has no page that lists their own crafts, so a hidden craft has to be found through search.
- Some sample details describe how a craft was made instead of the craft itself (for example "Loom: backstrap" on the huipil), and "Sheep wool" and "Wool" are two separate materials.
- The JavaScript parts (map, location picker, form buttons) are checked only by hand, and load times were never measured (NFR-03 partial).

**What changed since milestone 1**

At milestone 1 the project was an empty map on PostgreSQL with no models. The data model then grew beyond the plan: parts, details and colours (FR-25 to FR-27), stories (FR-28), reporting stories (FR-29), deleting an account (FR-30) and typing new materials (FR-31). Mobile support (NFR-01) was dropped, and six non-functional requirements were added for accessibility, security, error handling, deployment, content licensing and tests (NFR-08 to NFR-13).

Changes after the release:

| Issue | Change |
| --- | --- |
| #40 | The admin's report list opens the report instead of the reported craft |
| #39 | "Remove photo" button for new photo rows in the craft form |
| #38 | Welcome section on the home page, with live counts and how-to steps; can be hidden |
| #37 | Merging duplicate materials in the admin; the admin carries the site's name |
| #36 | Contributors shown by full name; 10 more sample crafts, 9 contributors, 5 more stories |

## Requirements addressed

28 of 31 functional and 11 of 13 non-functional requirements are completed: each is documented in the SRS, covered by automated tests (or a stated manual check) and live on the deployed site. The table groups them by area; the per-requirement table with every code, test and page link is [RequirementStatus.md](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/RequirementStatus.md).

| Area | Requirements | Code | Tests | On the site |
| --- | --- | --- | --- | --- |
| Browse, search, filter, map | FR-01 to FR-05, NFR-04 | [views.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/views.py), [filters.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/filters.py), [home.html](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/templates/craft1/home.html) | [craft1/tests.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/tests.py), [test\_home\_intro.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_home_intro.py) | [Map](https://indigenous-crafts-uhi6.onrender.com/), [list filtered to Türkiye](https://indigenous-crafts-uhi6.onrender.com/crafts/?country=TR) |
| Craft page and its content | FR-06 to FR-10, FR-21, FR-22, FR-25 to FR-27 | [models.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/models.py), [craft\_detail.html](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/templates/craft1/craft_detail.html), [people.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/templatetags/people.py) | [craft1/tests.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/tests.py), [test\_craft\_form\_extras.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_craft_form_extras.py), [test\_display\_names.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_display_names.py) | [Anatolian kilim](https://indigenous-crafts-uhi6.onrender.com/crafts/1/), [Sámi knife (parts)](https://indigenous-crafts-uhi6.onrender.com/crafts/12/) |
| Adding and editing crafts | FR-12 to FR-15, FR-23, FR-31, NFR-05 to NFR-07 | [forms.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/forms.py), [craft\_form.html](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/templates/craft1/craft_form.html) | [test\_craft\_form.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_craft_form.py), [test\_remove\_photo.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_remove_photo.py) | [Add craft](https://indigenous-crafts-uhi6.onrender.com/crafts/add/) (log in) |
| Accounts | FR-11, FR-30, NFR-02 | [accounts/views.py](https://github.com/cnblkGH/SWE573Repository/blob/main/accounts/views.py), [accounts/forms.py](https://github.com/cnblkGH/SWE573Repository/blob/main/accounts/forms.py) | [accounts/tests.py](https://github.com/cnblkGH/SWE573Repository/blob/main/accounts/tests.py) | [Register](https://indigenous-crafts-uhi6.onrender.com/accounts/register/) |
| Stories | FR-28 | [views.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/views.py) (`story_edit`) | [test\_stories.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_stories.py) | Stories on the [Anatolian kilim](https://indigenous-crafts-uhi6.onrender.com/crafts/1/) |
| Reports and moderation | FR-16, FR-17, FR-24, FR-29 | [moderation/admin.py](https://github.com/cnblkGH/SWE573Repository/blob/main/moderation/admin.py), [services.py](https://github.com/cnblkGH/SWE573Repository/blob/main/moderation/services.py), [craft1/admin.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/admin.py), [categories.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/categories.py), [materials.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/materials.py) | [test\_admin.py](https://github.com/cnblkGH/SWE573Repository/blob/main/moderation/test_admin.py), [test\_report\_views.py](https://github.com/cnblkGH/SWE573Repository/blob/main/moderation/test_report_views.py), [test\_category\_review.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_category_review.py), [test\_material\_merge.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_material_merge.py) | [Admin](https://indigenous-crafts-uhi6.onrender.com/admin/) (staff) |
| Privacy of locations | FR-15, NFR-06 | [models.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/models.py) (`public_location`) | [craft1/tests.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/tests.py) (`PublicLocationTests`) | [Map data](https://indigenous-crafts-uhi6.onrender.com/crafts/map-data/) |
| Accessibility, security, errors | NFR-08 to NFR-10 | [base.html](https://github.com/cnblkGH/SWE573Repository/blob/main/templates/base.html), [config/deploy.py](https://github.com/cnblkGH/SWE573Repository/blob/main/config/deploy.py), [templates/](https://github.com/cnblkGH/SWE573Repository/tree/main/templates) | [config/tests.py](https://github.com/cnblkGH/SWE573Repository/blob/main/config/tests.py), [test\_deploy.py](https://github.com/cnblkGH/SWE573Repository/blob/main/config/test_deploy.py) | [A missing page](https://indigenous-crafts-uhi6.onrender.com/no-such-page/) |
| Deployment, Docker, sample content, tests | NFR-11 to NFR-13 | [render.yaml](https://github.com/cnblkGH/SWE573Repository/blob/main/render.yaml), [Dockerfile](https://github.com/cnblkGH/SWE573Repository/blob/main/Dockerfile), [crafts.json](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/sample_data/crafts.json), [CREDITS.md](https://github.com/cnblkGH/SWE573Repository/blob/main/CREDITS.md) | [test\_sample\_data.py](https://github.com/cnblkGH/SWE573Repository/blob/main/craft1/test_sample_data.py), [verbose output](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/test-results/unit-tests.txt) | [API documentation](https://indigenous-crafts-uhi6.onrender.com/api/docs/) |

The issues after the release (#36 to #40) extend completed requirements rather than add new ones: names for contributors (FR-09), material merging (FR-31, FR-17), the welcome section (FR-01), clearing a photo row (FR-07, FR-08) and the report list link (FR-17). The SRS (version 1.1) records them: FR-08 and FR-09 modified, and FR-32 (merging materials) and FR-33 (the welcome section) added and completed.

## Requirements deferred or dropped

Three Could requirements were deferred, one requirement was dropped and one is partial. The deferred ones are now part of the plan for the final milestone, because the demo feedback asked for them.

| Requirement | Status | Justification | Next |
| --- | --- | --- | --- |
| FR-18 Comments | Deferred | Could. Stories (FR-28) already gave people a place for what a craft means to them, which is what the interviewees asked for, and the time went to Must and Should requirements | Planned: comments, reportable like stories (#49) |
| FR-19 Ratings | Deferred, will change | Could. Star ratings on cultural heritage (a ritual mask, a family's kilim) read badly; the feedback asked for a rating, but a simpler appreciation fits the content better | Planned as "Appreciate": one per user per craft, with a count (#51) |
| FR-20 Related crafts | Deferred | Could. Technique, tools and materials are free text or loosely shared, so "related" would match poorly | Planned once techniques and tools are shared lists (#54) |
| NFR-01 Desktop and mobile | Dropped | The map and the long craft form need a real mobile design and testing on phones. That time went into parts, stories and moderation. Bootstrap's grid is kept, but phones are not promised or tested | Stays dropped |
| NFR-03 Under 2 seconds with \~100 crafts | Partial | Database queries are bounded and tested (query counts don't grow), but load times were never measured, and the free host's sleep makes the first visit take about a minute | Measure on the deployed site with \~100 crafts |

## Design changes

The architecture was built as planned at milestone 1: one Django project rendered with templates, PostgreSQL everywhere, Leaflet for the map and the Django admin for moderation (TD-01 to TD-07). The changes are in the data model, in where some logic lives, and in hosting. The full design is in [Design.md](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/Design.md).

| Change | Reasoning | Issue |
| --- | --- | --- |
| Stories are a separate model, one per user per craft, with their own hiding and reporting | The interviews asked for the people and context behind an item, and several people can know the same craft | #19, #27 |
| Locations have a precision; region-only crafts are rounded on the server (`public_location()`) | The exact spot of a maker's home must never reach the browser, not even in the map data | #15, #22 |
| One query method decides what each user may see (`visible_to()`) | Hidden crafts and stories must be hidden the same way on every page, the map data and the list | #15, #19, #21 |
| One filter function shared by the list and the map | The map and the list must always show the same crafts for the same filters | #23 |
| Categories have a status (pending, approved, rejected) | Users can suggest a category without it appearing in the filters before an admin approves it | #29 |
| Moderation and category logic in small service modules that the admin calls | The admin actions stay thin, and the rules can be tested without the admin | #28, #29 |
| A fourth app, `filestore`, keeps photos in the database when deployed (TD-08) | The free host wipes its disk on every deploy; photos are resized on upload to keep the database small | #30 |
| Materials typed in the form are created at once; admins merge duplicates afterwards | A review step before use would have changed the form, the filters and the sample loader, and hidden new materials until approved | #26, #37 |
| Contributors shown by full name (`display_name` filter) | A customer-facing site reads better with real names than usernames | #36 |
| The welcome section is hidden by a cookie read on the server | The page is served without the section, so it doesn't flash before a script hides it | #38 |

## Test coverage

The project has 365 automated Django tests, run against PostgreSQL; at the release (329 tests) they covered 95% of the project's own code, statements and branches. On 5 December the full suite ran with 363 passing; the 2 failures were tests that still expected the admin title in lowercase after it was capitalised in #37, and the tests were corrected the same day. The plan and the manual checks are in [TestPlan.md](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/TestPlan.md); the release run's [verbose output](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/test-results/unit-tests.txt) and [coverage report](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/test-results/coverage.txt) are in the repository.

**Tested automatically**

- Model rules and database constraints: unique names in any case, one target per report, one story per user per craft, `public_location()` never returning the exact point, `visible_to()` for visitors, owners and staff.
- Every view through its URL: status codes, redirects, permissions (login, owner, staff), CSRF, what is and isn't in the HTML or JSON, and that the number of database queries doesn't grow with more crafts.
- Forms and validation: required fields, photo size and type, resizing, coordinates in range, parts, details, sources, typed materials, category suggestions.
- Admin actions: hiding, unhiding, deleting and dismissing reports; category review; material merging; the admin's site name.
- Deployment settings with `DEBUG=False`: HTTPS redirect, HSTS, secure cookies, password rules, error pages, both photo storages.
- The sample data loader and its licence credits, and a check that every URL of the site is in the API documentation.

**Not tested automatically, and why**

| Not covered | Why | How it is checked instead |
| --- | --- | --- |
| The JavaScript: map, clustering, location picker, "add another" rows, "Remove photo", hiding the welcome section | Django's test client doesn't run JavaScript; a browser test setup (such as Playwright) was not worth its cost for these few scripts | By hand in the browser for each issue, with the keyboard and the axe checker |
| Load times (NFR-03) | Needs a realistic data set and measurements on the host, and the free host's sleep distorts them | Query counts are tested instead; timing is open |
| Phones and small screens | NFR-01 was dropped | Not checked |
| The deployed site and the Docker image | They depend on Render and Docker, outside the test run | Manual checks M1 to M11; two of them (a fresh Docker clone, "Try it out" in the deployed API docs) are still to be recorded |
| Outside services: map tiles, CDN files | Not under the project's control | Seen working in the manual checks |

The verbose output and the coverage report will be regenerated for the final milestone, since they still show the release run of 329 tests.

## Deployment status

The site is live at <https://indigenous-crafts-uhi6.onrender.com> and runs the latest `main`; it is also dockerized and runs locally with one command.

|  |  |
| --- | --- |
| Live site | <https://indigenous-crafts-uhi6.onrender.com> |
| API documentation | <https://indigenous-crafts-uhi6.onrender.com/api/docs/> (OpenAPI source: [openapi.yaml](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/openapi.yaml)) |
| Repository | <https://github.com/cnblkGH/SWE573Repository> |
| Hosting | Render's free plan, from the Blueprint in [render.yaml](https://github.com/cnblkGH/SWE573Repository/blob/main/render.yaml): a gunicorn web service and a PostgreSQL database. Every push to `main` redeploys; [build.sh](https://github.com/cnblkGH/SWE573Repository/blob/main/build.sh) runs the migrations, `collectstatic` and the sample data loader |
| Docker | `docker compose up --build` runs the site and its database at <http://localhost:8000> with the sample data ([Installation.md](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/Installation.md)) |
| Security | HTTPS enforced with HSTS and secure cookies; the secret key exists only in Render's dashboard |

**Known issues**

- **The free server sleeps** after 15 minutes without visitors, so the first page after that takes about a minute.
- **The free database expires on 30 December 2026.** Starting over takes a Blueprint sync and a redeploy (steps in the README), and the sample data reloads itself; anything added by users would be lost.
- **Test data on the live site:** a test craft named "craft", the materials "material1" and "Material2", and a "Pottery" category next to "Ceramics". They show up in the filters and in the welcome section's counts (24 crafts from 14 countries instead of 23 from 13), and will be removed in the admin.
- **One outdated photo credit:** the Inuit soapstone carving's caption on the live site still has the old credit. The loader only adds missing crafts, so the corrected credit in the sample data didn't reach the live database; it is to be fixed in the admin, and the loader will get an update mode (#41).
- **No email:** the site sends no email, so there is no password reset.

## Reflection

The biggest lesson was that free text is cheap to build and expensive later: every field I left as plain text came back as a problem once the data and the customer were real.

- **Free text pushes the structure problem downstream.** Materials typed by users created duplicates ("woll", "Sheep wool" next to "Wool"), so merging had to be added afterwards (#37). Size as text can't be compared, and tools as one comma-separated line repeat the same tool under several names. The plan treated these as simple fields; the build showed they are data people want to filter, compare and explain.
- **Realistic data is part of the product.** The demo feedback found a detail on the huipil ("Loom: backstrap") that describes how it was made, not the object, and the tests and my own checks had missed it. Tests check that the code works, not that the content makes sense to someone who knows the craft.
- **Search by name was enough on paper, not in use.** Once crafts had parts, details, stories and contributors, people expected to find a craft by any of those. FR-02 was written when a craft was little more than a name and a photo.
- **Moderation needs a path back for the owner.** The plan covered hiding content, but not how its owner finds it again to fix it; that is where the "My crafts" page came from.
- **The admin is a user interface too.** In the report list, the link to the report was hidden behind the link to the craft (#40), and the admin said "Django administration". Staff are users, and the customer sees the admin in a demo.
- **Categories don't fit everything.** A beaded mask or nazar beads ended up under "Other", and suggested categories wait for approval. A single category per craft was a simplification the content doesn't fully support; that question is on hold for now.
- **A one-person schedule needs explicit scope cuts.** Dropping mobile (NFR-01) and leaving the Could requirements out early is what made a complete, tested MVP possible. The same will be needed for the final milestone, which is why some feedback items are scrapped rather than squeezed in.

## Plan to the final milestone

The plan is 17 issues, #41 to #57, built in this order: first the sample data, then search and the craft form's structured fields, then the social features, then the smaller extras. The order follows the demo feedback's priorities (search, units and social features were marked crucial) and the dependencies between issues. Each issue gets its own branch, tests and acceptance criteria as before; the planned requirements are already in the SRS (FR-34 to FR-48, with FR-18 to FR-20 changed), and the design changes go into the design document as they are built.

| # | Issue | Size | Needs |
| --- | --- | --- | --- |
| 41 | Sample data fixes: details that describe the process, Sheep wool → Wool, tool names cleaned up, a loader update mode, the live clean-up, updated demo numbers | S | – |
| 42 | Search across name, description, culture, technique, tools, maker, materials, parts and details; accents and small typos; "matched in …" on the results | M | – |
| 43 | Type-to-search boxes for the filter dropdowns | S | #42 |
| 44 | Measurements with units: length, width, height, depth, diameter, weight, each with a unit and "approximate" | M | – |
| 45 | Craft date: exact, around, between two years, a century, or unknown | S | – |
| 46 | Techniques, tools and materials as shared lists with descriptions: popovers on the craft page, a glossary page, admin merge, suggestions while typing | M–L | #43 |
| 47 | Profile pages and "My crafts" (with hidden items and their reasons); a "People" tab in search | M | #42 |
| 48 | Following users, and a feed of their new crafts and stories | M | #47 |
| 49 | Comments, reportable and hideable like stories (FR-18) | M | #47 |
| 50 | Following a craft: its new stories, comments and updates in the feed | S | #48, #49 |
| 51 | "Appreciate" a craft  (FR-19) | S | – |
| 52 | Activity for owners: content hidden or unhidden, comments, appreciations, new followers | S–M | #49, #50, #51 |
| 53 | Collections: save crafts to named lists, public or private | M | #47 |
| 54 | Related crafts by technique, tools, material and country (FR-20) | S | #46 |
| 55 | "Search this area" on the map, using the rounded public coordinates | S–M | – |
| 56 | Admin in the site's colours, with a "Needs attention" box for open reports and pending categories | S | – |
| 57 | Banning users: a reason, sessions ended, a message at login with a way to contact the moderators; contributions stay | S–M | – |

After the issues: update the SRS, design, requirement status, test plan, installation guide and API documentation from the change log; regenerate the verbose test output and the coverage report; and recreate the database before it expires on 30 December 2026.

Open question: the date of the final milestone, which decides how far down this list the work can go. Issues #55 to #57 are the first to cut if time runs short.

## AI usage in this period

I used one assistant, Claude (Anthropic), for the whole period; reliance went from moderate for the first models to high for the features, deployment and documents, while the decisions, the checks and every commit stayed mine. The full account is in [AI\_USAGE.md](https://github.com/cnblkGH/SWE573Repository/blob/main/deliverables/AI_USAGE.md), with a per-issue log for #15 to #32 and #35 in the [AI development log](https://github.com/cnblkGH/SWE573Repository/blob/main/Documents/AI_Development_Log.md).

| Work | Issues | How I used it | Reliance | How I checked it |
| --- | --- | --- | --- | --- |
| Models | #15, #17 to #19 | Asked for model and admin code, then changed or rejected parts of it | Moderate | Changes and rejections logged per issue; tests; admin checks |
| Pages, forms, moderation, storage, sample data, error pages | #20 to #31, #35 | Asked for an explanation of each issue first, then built it with its snippets and drafts | High | Tests for every acceptance criterion; every criterion checked by hand in the browser; keyboard and axe checks |
| Deployment | #32 | Compared free hosts; drafted `render.yaml`, `build.sh` and the deployment settings | High for the files | Live checks; the host choice, the accounts and the secret key were mine alone |
| Deliverables and Docker | #34 | Drafted the documents and the Docker setup from the code, issues and log | High for the text | Checked against the code and the live site; tests, Docker run |
| Demo preparation and fixes | #36 to #40 | Explained each change, drafted the code, tests and change log in my working copy | High | I ran the tests and checked every change in the browser and on the deployed site before committing |

**What my checks caught**

- A story hidden by an admin was still shown (#21): all tests passed, my manual check found it.
- Error messages never appeared because the browser's own check stopped the form first (#25).
- An admin ordering that crashed every report page (#28) and a float that broke a decimal field in the sample data (#31): found by the tests before merging.
- A sample photo credit that pointed to a different photo (#36): found when the credits were checked again against Wikimedia Commons. The report list opening the craft instead of the report (#40): found by me while trying the admin for the demo.
- After #37 I changed the admin titles to capitalised wording; the next full test run showed that two tests still expected the old wording, and I corrected them.

**What I take from it**

The assistant made the build faster, but it is confident when it is wrong, and neither it nor my tests noticed that a sample detail described the loom instead of the huipil; the class did. Content that has to be true about a real craft, licences, hosting choices and what users actually need had to come from me and from people.
