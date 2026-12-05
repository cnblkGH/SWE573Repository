# Test plan and results

Project: **Indigenous Crafts Showcase**, milestone review (`main` after #40)

Contents: 1 Summary, 2 Test plan, 3 Automated test results, 4 Manual checks, 5 Defects, 6 Verbose output.

## 1. Summary

| Kind | What | Result |
| --- | --- | --- |
| Automated tests | 365 Django tests (unit and integration), run against PostgreSQL | All pass; verbose output in [test-results/unit-tests.txt](test-results/unit-tests.txt) |
| Coverage | Line and branch coverage of the project's own code | Total on the last line of [test-results/coverage.txt](test-results/coverage.txt); 95% at the release (329 tests) |
| Manual checks | The deployed site, the Docker setup, keyboard and axe checks | Section 4 |

Every Must requirement is covered by automated tests; the requirement-to-test mapping is in [RequirementStatus.md](RequirementStatus.md).

## 2. Test plan

### 2.1 Purpose and scope

Show that the system does what the [SRS](SRS.md) asks for, on the deployed site and locally. In scope: every completed requirement (FR-01 to FR-17, FR-21 to FR-33, NFR-02 to NFR-13), the error pages, the deployment settings, the Docker setup and the API documentation. Out of scope: the requirements planned for the final milestone (FR-18 to FR-20, FR-34 to FR-48; each will get tests in its issue), NFR-01 (dropped), load testing.

### 2.2 Approach

| Level | Tool | What it covers |
| --- | --- | --- |
| Unit | Django `TestCase` / `SimpleTestCase` | Model rules and constraints (`public_location()`, `visible_to()`, unique names, attributes, reports), forms, the storage class, the settings helpers, the sample data command |
| Integration | Django test client | Every view through its URL: status codes, redirects, templates, permissions (login, owner, staff), CSRF, what is and isn't in the HTML or JSON, number of database queries |
| Settings | Tests with `override_settings` and `DEBUG=False` | Error pages, HTTPS redirect, HSTS, secure cookies, password rules, static files, both photo storages |
| API documentation | Django test client | Every URL of the site is in `openapi.yaml`, every documented path exists, `/api/docs/` and the YAML load |
| Manual | Browser, keyboard, axe | The map, the location picker, clustering, the deployed site, Docker (section 4) |

Each issue from #15 on added tests for its acceptance criteria before it was merged. A bug found later got a test that failed before the fix.

### 2.3 Environment

| | Local | Deployed |
| --- | --- | --- |
| OS | Windows | Linux (Render) |
| Python | 3.13 | 3.13 |
| Django | 6.1.3 | 6.1.3 |
| Database | PostgreSQL 17 in Docker | Render PostgreSQL |
| Web server | test client / `runserver` | gunicorn 26.2.0 |
| Browser for manual checks | A desktop browser with the axe extension | A desktop browser |

The tests create their own empty test database each run, with the migrations (starter categories and colours) applied. Photo tests use small generated images and a temporary media folder or the database storage.

### 2.4 Pass criteria

- All automated tests pass on the tested commit, with `DEBUG` off (the default in tests).
- Every manual check in section 4 passes.

### 2.5 Defect management

A defect found while building or checking an issue is fixed on the same branch, with a test that reproduces it; defects in released work get their own commit referring to the issue. Section 5 lists the defects found.

## 3. Automated test results

Run on `main` after #40 with `python manage.py test -v 2` (Windows, Python 3.13, PostgreSQL 17 in Docker).

| Test file | Tests | What it covers |
| --- | --- | --- |
| `craft1/tests.py` | 81 | Models, `public_location()`, `visible_to()`, parts, attributes, colours, stories; home page, craft page, map data, search and filters, pagination, query counts |
| `craft1/test_craft_form.py` | 33 | Adding, editing and deleting crafts: required fields, location, photos (type, size, resize, alt text), owner checks |
| `craft1/test_craft_form_extras.py` | 34 | Colours, new materials, parts, attributes, sources and category suggestions in the form |
| `craft1/test_stories.py` | 21 | Writing, editing and deleting stories, escaping, hidden stories, links on the craft page |
| `craft1/test_category_review.py` | 15 | Category list, approve, merge, reject in the admin |
| `craft1/test_sample_data.py` | 23 | `load_sample_data`: loading, running twice, broken data, `--remove`, credits, contributor names |
| `craft1/test_display_names.py` | 7 | Contributors shown by name on the craft page, in stories and on the report form; "deleted user" |
| `craft1/test_material_merge.py` | 8 | Merging materials in the admin: staff only, counts, the confirmation step, crafts and parts, nothing to merge, the filter afterwards |
| `craft1/test_home_intro.py` | 9 | The welcome section: counts of public crafts, register or add-a-craft link, hiding with the cookie, not on the list page |
| `craft1/test_remove_photo.py` | 3 | "Remove photo" on new photo rows, the checkbox on saved photos, cleared rows skipped |
| `accounts/tests.py` | 29 | Register, log in, log out, header, delete account |
| `moderation/tests.py` | 12 | Report model: one target, one open report, deletion |
| `moderation/test_report_views.py` | 22 | Report pages for crafts and stories |
| `moderation/test_admin.py` | 20 | Report admin, hide, dismiss, delete, unhide; each row links to its report |
| `filestore/tests.py` | 17 | Database storage, serving stored photos, photos through the form with the database storage |
| `config/tests.py` | 9 | Error pages with `DEBUG=False`, CSRF page, debug pages |
| `config/test_deploy.py` | 12 | Deployment settings, HTTPS redirect, HSTS, secure cookies, password rules |
| `config/test_api_docs.py` | 7 | Every URL documented in `openapi.yaml`, the docs page and the YAML file |
| `config/test_admin_site.py` | 3 | The admin's site name on the login and start pages, the "View site" link |
| **Total** | **365** | **All pass** |

The output lists every test by name and result; it is in [test-results/unit-tests.txt](test-results/unit-tests.txt). The coverage report ([test-results/coverage.txt](test-results/coverage.txt)) shows, per file of the project's own code (without migrations and tests), the statements and branches run by the tests and the lines that were not; the total is on its last line.

The suite was also run once with `DEBUG=False` after `collectstatic` (the deployed settings), and the photo tests with both `MEDIA_STORAGE` settings.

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
| M10 | Docker: on a fresh clone, `docker compose up --build` gives the site with the 23 sample crafts and their photos at `http://localhost:8000`; adding a craft with a photo works; the API docs open at `/api/docs/` | NFR-11, TD-11 | To be filled in after the check |
| M11 | `/api/docs/` on the deployed site shows every endpoint; "Try it out" on `/crafts/map-data/` returns the crafts | API documentation | To be filled in after the check |
| M12 | The home page with the welcome section shown passes the axe check; "Hide" and "What is this site?" work with the keyboard and the map fills the space | FR-33, NFR-08 | To be filled in after the check |
| M13 | In the craft form, "Remove photo" appears once a file or text is entered and clears the row; the craft saves without the cleared row | FR-08 | To be filled in after the check |

## 5. Defects

Defects found during development, each fixed in its issue with a test:

| # | Found in | Defect | Found by | Fix |
| --- | --- | --- | --- | --- |
| D1 | #15 | The admin listed two photos of the same craft as "Photo 0 of …" on the delete page | Manual admin check | `Photo.__str__` shows the file name |
| D2 | #21 | A story hidden by an admin was still shown on the craft page to visitors | Manual check (hidden story in a private window) | The page loads stories through `visible_to()`; tests with a hidden story added |
| D3 | #25 | Error messages didn't appear when required fields were empty: the browser's own check stopped the form | Manual check | `novalidate` on all forms, so the server shows every error |
| D4 | #28 | Every report admin page failed with `FieldError: Cannot resolve keyword 'open_first'` | Automated tests | `get_ordering()` returns the ordering expression instead of an annotation name |
| D5 | #31 | Loading the sample data failed with "no more than 6 decimal places" | Automated tests | Coordinates converted with `Decimal(str(value))`, rounded to 6 decimals |
| D6 | #36 | The photo credit of the Inuit soapstone carving pointed to a different photo on Wikimedia Commons | Checking the credits against Commons again | Author, licence and link corrected in `crafts.json` and `CREDITS.md`; the deployed caption is corrected in the admin |
| D7 | #40 | In the admin's report list, clicking a row opened the reported craft instead of the report: the item's own link sat inside Django's link to the report | Manual admin check while preparing the demo | The column shows the item's name as plain text; tests that the row links to the report and the report page to the item |

## 6. Verbose output

- [test-results/unit-tests.txt](test-results/unit-tests.txt): `python manage.py test -v 2` on `main` after #40
- [test-results/coverage.txt](test-results/coverage.txt): `coverage report` on the same run

How to run them is in [Installation.md](Installation.md), section 6.
