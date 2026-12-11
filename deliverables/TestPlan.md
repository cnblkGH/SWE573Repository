# Test plan and results

Project: **Indigenous Crafts Showcase**, final code submission (`main`, 6 December 2026)

Contents: 1 Summary, 2 Test plan, 3 Automated test results, 4 Manual checks, 5 Defects, 6 Verbose output.

## 1. Summary

| Kind | What | Result |
| --- | --- | --- |
| Automated tests | 634 Django tests (unit and integration), run against PostgreSQL | All pass; verbose output in [test-results/unit-tests.txt](test-results/unit-tests.txt) |
| Coverage | Line and branch coverage of the project's own code | **93%** (3,287 statements, 928 branches); [test-results/coverage.txt](test-results/coverage.txt) |
| Manual checks | The deployed site, the Docker setup, keyboard and axe checks, the parts that need a browser (map, popovers, typing in lists) | Section 4 |

Every requirement is covered by automated tests, most of them by the tests of the issue that built it; the requirement-to-test mapping is in [RequirementStatus.md](RequirementStatus.md).

## 2. Test plan

### 2.1 Purpose and scope

Show that the system does what the [SRS](SRS.md) asks for, on the deployed site and locally. In scope: every requirement (FR-01 to FR-49, NFR-02 to NFR-13), the error pages, the deployment settings, the Docker setup, the sample data and the API documentation. Out of scope: NFR-01 (dropped), load testing (NFR-03 is checked through query counts only).

### 2.2 Approach

| Level | Tool | What it covers |
| --- | --- | --- |
| Unit | Django `TestCase` / `SimpleTestCase` | Model rules and constraints (`public_location()`, `visible_to()`, unique names, attributes, reports with three targets, follows, collections, measurements, year ranges, material groups), the helpers (`search.py`, `dates.py`, `units.py`, `terms.py`, `related.py`, `feed.py`, `activity.py`, `bans.py`), forms, the storage class, the settings helpers, the sample data command |
| Integration | Django test client | Every view through its URL: status codes, redirects, templates, permissions (login, owner, staff, banned), CSRF, what is and isn't in the HTML or JSON, number of database queries |
| Settings | Tests with `override_settings` and `DEBUG=False` | Error pages, HTTPS redirect, HSTS, secure cookies, password rules, static files, both photo storages |
| Data migrations | Tests calling the migration helpers | Techniques and tools split from the old text fields (0012), public coordinates filled (0021) |
| API documentation | Django test client | Every URL of the site is in `openapi.yaml`, every documented path exists, `/api/docs/` and the YAML load |
| Accessibility | Tests that compute the contrast from `admin.css`; manual axe and keyboard checks | NFR-08 |
| Manual | Browser, keyboard, axe, cURL | The JSON answers of the API scenarios ([API.md](API.md)), the map, "Search this area", the location picker, clustering, popovers, typing in the filter lists, the deployed site, Docker (section 4) |

Each issue from #15 on added tests for its acceptance criteria before it was merged. A bug found later got a test that failed before the fix.

### 2.3 Environment

| | Local | Deployed |
| --- | --- | --- |
| OS | Windows 11 | Linux (Render) |
| Python | 3.13 | 3.13 |
| Django | 6.1.3 | 6.1.3 |
| Database | PostgreSQL 17 in Docker | Render PostgreSQL |
| Web server | test client / `runserver`; gunicorn 26.2.0 in Docker | gunicorn 26.2.0 |
| Browser for manual checks | A desktop browser with the axe extension | A desktop browser |

The tests create their own empty test database each run, with the migrations (starter categories, colours and the PostgreSQL extensions `pg_trgm` and `unaccent`) applied. Photo tests use small generated images and a temporary media folder or the database storage.

### 2.4 Pass criteria

- All automated tests pass on the tested commit, with `DEBUG` off (the default in tests).
- Every manual check in section 4 passes.

### 2.5 Defect management

A defect found while building or checking an issue is fixed on the same branch, with a test that reproduces it; defects in released work get their own commit referring to the issue. Section 5 lists the defects found.

## 3. Automated test results

Run on the final `main` (11 December 2026, after #58) with `coverage run manage.py test -v 2` (Windows 11, Python 3.13, PostgreSQL 17 in Docker): `Ran 634 tests in 1420.771s`, `OK`. The run at the code submission (6 December 2026) had 616 tests, all passing, with 96% coverage; #58, added after the code freeze with the instructor's permission, brought 18 more tests.

| Test file | Tests | What it covers | Issues |
| --- | --- | --- | --- |
| `craft1/tests.py` | 81 | Models, `public_location()`, `visible_to()`, parts, attributes, colours, stories; home page, craft page, map data, search and filters, pagination, query counts | #15 to #23 |
| `craft1/test_craft_form.py` | 33 | Adding, editing and deleting crafts: required fields, location, photos (type, size, resize, alt text), owner checks | #25 |
| `craft1/test_craft_form_extras.py` | 34 | Colours, new materials, parts, attributes, sources and category suggestions in the form | #26 |
| `craft1/test_stories.py` | 21 | Writing, editing and deleting stories, escaping, hidden stories, links on the craft page | #27 |
| `craft1/test_category_review.py` | 15 | Category list, approve, merge, reject in the admin | #29 |
| `craft1/test_sample_data.py` | 31 | `load_sample_data`: loading, running twice, broken data, `--remove`, `--update`, credits, contributor names, content checks on `crafts.json` | #31, #36, #41 |
| `craft1/test_display_names.py` | 7 | Contributors shown by name, linked to their profile; "deleted user" | #36, #47 |
| `craft1/test_material_merge.py` | 8 | Merging materials in the admin: staff only, counts, the confirmation step, crafts and parts, the filter afterwards | #37 |
| `craft1/test_home_intro.py` | 9 | The welcome section: counts, register or add-a-craft link, hiding with the cookie | #38 |
| `craft1/test_remove_photo.py` | 3 | "Remove photo" on new photo rows, the checkbox on saved photos | #39 |
| `craft1/test_search.py` | 20 | Normalizing, each kind of field, every word must match, typos, ranking, "matched in", hidden crafts, map and list agree, query count, the search staying current, `rebuild_search` | #42 |
| `craft1/test_searchable_filters.py` | 5 | Tom Select loaded with integrity hashes on pages with filters, the selects marked searchable, same parameters | #43 |
| `craft1/test_measurements.py` | 14 | Kinds, units, base unit, approximate, one per kind, the formset, the craft page, the search | #44 |
| `craft1/test_year_made.py` | 10 | Exact, around, between, century, unknown; the rules, the form, the display, the migration | #45 |
| `craft1/test_glossary.py` | 40 | Techniques, tools, descriptions, material groups and their rules, the filter with kinds, the search, the form, popovers, the glossary page, merging, the sample glossary, the data migration helpers, query counts | #46 |
| `craft1/test_profiles.py` | 17 | Profile pages, what each viewer sees, hidden items for the owner, People search with accents | #47 |
| `craft1/test_follow.py` | 16 | Following people, the constraints, the feed (order, hidden content, paging, query count) | #48 |
| `craft1/test_comments.py` | 19 | Writing, deleting, hiding and reporting comments; length; deleted with the craft or the account | #49 |
| `craft1/test_craft_follow.py` | 20 | Following crafts, meaningful changes, the four kinds of feed items, no duplicates, hidden crafts drop out | #50 |
| `craft1/test_appreciate.py` | 10 | Appreciating once, taking it back, not your own craft, counts on the page and cards | #51 |
| `craft1/test_activity.py` | 14 | Which events are written (hidden, shown, comments, appreciations, follows), not for your own actions, read and unread, the menu count | #52 |
| `craft1/test_collections.py` | 16 | Saving, names in any case, public and private, owner-only changes, hidden crafts inside, the profile list | #53 |
| `craft1/test_related.py` | 7 | The score, ties, what is shared, hidden crafts, query count | #54 |
| `craft1/test_map_area.py` | 10 | Public coordinates, the area filter on the list and the map, the exact point never used, the date line, broken areas, the button | #55 |
| `craft1/test_admin_theme.py` | 9 | The admin's CSS, WCAG AA contrast in light and dark, the "Needs attention" box and its links, only for allowed staff | #56, #57 |
| `accounts/tests.py` | 29 | Register, log in, log out, header, delete account | #24 |
| `accounts/test_bans.py` | 16 | Banning and lifting, staff and yourself skipped, sessions ended, the suspended page, messages to the moderators, sorting and filters in the admin | #57 |
| `moderation/tests.py` | 12 | Report model: one target, one open report, deletion | #19 |
| `moderation/test_report_views.py` | 22 | Report pages for crafts and stories | #28 |
| `moderation/test_admin.py` | 20 | Report admin, hide, dismiss, delete, unhide; each row links to its report | #28, #40 |
| `filestore/tests.py` | 17 | Database storage, serving stored photos, photos through the form with the database storage | #30 |
| `config/tests.py` | 9 | Error pages with `DEBUG=False`, CSRF page, debug pages | #35 |
| `config/test_deploy.py` | 12 | Deployment settings, HTTPS redirect, HSTS, secure cookies, password rules | #32 |
| `config/test_api_docs.py` | 10 | Every URL documented in `openapi.yaml`, the docs page and the YAML file; "Try it out" for POST with the CSRF token in the header | #34, #58 |
| `craft1/test_json_api.py` | 15 | The JSON answers of commenting, saving to a collection and appreciating, their errors, 403 for visitors, the CSRF token in the header with the CSRF check on | #58 |
| `config/test_admin_site.py` | 3 | The admin's site name on the login and start pages, the "View site" link | #37 |
| **Total** | **634** | **All pass** | |

The output lists every test by name and result; it is in [test-results/unit-tests.txt](test-results/unit-tests.txt). The coverage report ([test-results/coverage.txt](test-results/coverage.txt)) shows, per file of the project's own code (without migrations and tests), the statements and branches run by the tests and the lines that were not; the total, 93%, is on its last line. Coverage was 96% at the 6 December run; it is lower now because that run didn't yet include the final sample-data loader (`craft1/sample.py`: dates, comments, follows, appreciations, collections), about 80 of whose lines no unit test runs. That part is checked by loading the data (M14, M20). Everything #58 added is fully covered.

The suite was also run with `DEBUG=False` after `collectstatic` (the deployed settings), and the photo tests with both `MEDIA_STORAGE` settings.

The final sample data (dates, longer stories, comments, follows, appreciations, collections and the two demo accounts) is checked by loading it into an empty database and with `--update` into an existing one (section 4, M14 and M20); the loader's validation refuses broken data before anything is saved.

## 4. Manual checks

| # | Check | Requirements | Result |
| --- | --- | --- | --- |
| M1 | The deployed site loads over HTTPS; `http://` redirects to `https://` | NFR-09, NFR-11 | Passed |
| M2 | Styles, map, clustering and the sample photos show on the deployed site | FR-04, NFR-04, NFR-11 | Passed |
| M3 | After a manual redeploy, the sample photos and a newly uploaded photo are still there | NFR-11, TD-08 | Passed |
| M4 | Registering with the password "12345678" is refused; a new user can add a craft with a photo and write a story | FR-11, FR-12, FR-28, NFR-02 | Passed |
| M5 | The staff demo account opens the admin and reviews reports and categories | FR-17, FR-24 | Passed |
| M6 | Error pages on the deployed site: 404, 403, "form expired" (log out in another tab, then send a form); an unexpected error appears in the host's log | NFR-10 | Passed |
| M7 | The axe extension finds no serious or critical issues on the home page, the craft page, the craft form and the 404 and 403 pages | NFR-08 | Passed |
| M8 | Keyboard only: skip link, header, filters, a craft page, the craft form including "Use the map centre" | FR-14, NFR-08 | Passed |
| M9 | `python manage.py check --deploy` with the deployed settings shows only W021 | NFR-09 | Passed |
| M10 | Docker: `docker compose up --build` gives the site with the 23 sample crafts and their photos at `http://localhost:8000`; adding a craft with a photo works; the API docs open at `/api/docs/` | NFR-11, TD-11 | To be confirmed |
| M11 | `/api/docs/` on the deployed site shows every endpoint; "Try it out" on `/crafts/map-data/` returns the crafts | API documentation | To be confirmed |
| M12 | The welcome section: "Hide" and "What is this site?" work with the keyboard and the map fills the space | FR-33, NFR-08 | To be confirmed |
| M13 | In the craft form, "Remove photo" appears once a file or text is entered and clears the row | FR-08 | To be confirmed |
| M14 | Docker: the loader adds the comments, follows, appreciations and collections, `--update` the new dates and stories; after a password is set in the admin, `sample-zeynep` logs in and sees her feed and collections | FR-42, FR-45, NFR-12 | To be confirmed |
| M15 | The filter lists can be typed into ("wo" shows Wool and Wood) and used with the keyboard | FR-35, NFR-08 | To be confirmed |
| M16 | Popovers on techniques, tools and materials open with a click and with the keyboard, and close with Escape | FR-39, NFR-08 | To be confirmed |
| M17 | After moving the map, "Search this area" appears above it and limits the map and the list; "Show all areas" removes it | FR-46 | To be confirmed |
| M18 | The admin in the site's colours in light and dark mode; the "Needs attention" box links to the filtered lists | FR-48, NFR-08 | To be confirmed |
| M19 | Banning a user logs them out; their login shows the suspended page; a message reaches the admin; logging in as staff in the same browser closes the page; lifting the ban lets them in again | FR-47 | To be confirmed |
| M20 | The deployed site after the final deploy: the sample data with its dates, stories and comments; `sample-zeynep` logs in | NFR-11 | Data passed on 6 December (the kilim shows its dates, stories, comments, 6 appreciations and 2 followers); the login of `sample-zeynep` to be confirmed after her password is set in the admin |
| M21 | The three scenarios in [API.md](API.md), run with cURL against the deployed site: login gives `302`; the comment `201`, the collection `201` (and `200` with `"added": false` a second time), the appreciation `200`; an empty comment `400`; without `Accept: application/json` the same requests redirect as in the browser | FR-18, FR-19, FR-45 | To be confirmed after the deploy |
| M22 | Swagger UI on the deployed site, logged in: `POST /crafts/{pk}/appreciate/` with Try it out answers `200` with the JSON; not logged in, `403` with `{"error": "Log in to do this."}` | #58 | Passed (11 December) |

## 5. Defects

Defects found during development, each fixed in its issue with a test:

| # | Found in | Defect | Found by | Fix |
| --- | --- | --- | --- | --- |
| D1 | #15 | The admin listed two photos of the same craft as "Photo 0 of …" on the delete page | Manual admin check | `Photo.__str__` shows the file name |
| D2 | #21 | A story hidden by an admin was still shown on the craft page to visitors | Manual check (hidden story in a private window) | The page loads stories through `visible_to()`; tests with a hidden story added |
| D3 | #25 | Error messages didn't appear when required fields were empty: the browser's own check stopped the form | Manual check | `novalidate` on all forms, so the server shows every error |
| D4 | #28 | Every report admin page failed with `FieldError: Cannot resolve keyword 'open_first'` | Automated tests | `get_ordering()` returns the ordering expression instead of an annotation name |
| D5 | #31 | Loading the sample data failed with "no more than 6 decimal places" | Automated tests | Coordinates converted with `Decimal(str(value))`, rounded to 6 decimals |
| D6 | #36 | The photo credit of the Inuit soapstone carving pointed to a different photo on Wikimedia Commons | Checking the credits against Commons again | Author, licence and link corrected in `crafts.json` and `CREDITS.md` |
| D7 | #40 | In the admin's report list, clicking a row opened the reported craft instead of the report | Manual admin check while preparing the demo | The column shows the item's name as plain text; tests that the row links to the report |
| D8 | #41 | Sample details described how a craft was made (the loom of the huipil) instead of the object | Class feedback at the MVP presentation | Details rewritten; content checks on `crafts.json` |
| D9 | #46 | The craft page needed one more query when a craft had no tools, so the query-count test failed | Automated tests | The test data gives the craft a tool; the prefetch is the same either way |
| D10 | #47 | The last letter of the header search placeholder ("Search crafts and people") was cut off | Manual check | The search box is wider on large screens |
| D11 | #57 | After a banned login, logging in as staff in the same browser still showed the suspended page, and a message could be sent in the banned user's name | Manual check | A successful login forgets the banned account; logged-in users are sent home; a test for it |
| D12 | After #57 | The full test run had 4 failures and 2 errors in older tests: a test category clashing with a starter one, the display-name tests expecting the old markup, a profile test using the craft's owner as the "other" user, and the ban tests reading the admin's column headers through an internal helper | Full test run before the final submission | The tests corrected; 616 pass |
| D13 | Sample data | "A workshop in İznik" was given as the tile's maker; the kilim and the Bizen jar had no date made although their photo sources date them | Data review before the final presentation | Maker removed (and `--update` now updates the maker), dates added (20th and 16th century) |
| D14 | #58 | Swagger prefilled the `csrfmiddlewaretoken` form field with `string`, which Django checks before the `X-CSRFToken` header, so every POST from Swagger got "This form has expired" | Trying it on the deployed site | The docs page removes that field before sending; a test checks it |
| D15 | After #58 | Sample accounts renamed in the admin (without `sample-`) made the next deploy load all 23 sample crafts a second time | Duplicates seen on the live map | The live database was recreated; the `sample-` usernames must stay, since the loader recognises its accounts by them |

## 6. Verbose output

- [test-results/unit-tests.txt](test-results/unit-tests.txt): `python manage.py test -v 2` on `main` at the final code submission
- [test-results/coverage.txt](test-results/coverage.txt): `coverage report` on the same run

How to run them is in [Installation.md](Installation.md), section 6.
