# Milestone 2 report: Indigenous Crafts Showcase

## Links

- Deployed site: <https://indigenous-crafts-uhi6.onrender.com>. The free server sleeps after 15 minutes without visitors, so the first page can take up to a minute.
- API documentation: <https://indigenous-crafts-uhi6.onrender.com/api/docs/> (source: [deliverables/openapi.yaml](../deliverables/openapi.yaml))
- Repository: <https://github.com/cnblkGH/SWE573Repository>
- Run it locally: `docker compose up --build`, then <http://localhost:8000> ([Installation.md](../deliverables/Installation.md))
- Accounts: anyone can register on the site. The staff demo account is given with the submission, not in the repository.

## 1. Where the project stands

At milestone 1 the site was an empty map on PostgreSQL, with no models. Now it is a working, deployed MVP:

- Visitors browse crafts on a clustered world map and in a list, search by name, filter by country, category, material and colour, and open craft pages with photos, the maker, how the item was made, its materials and parts, colours, details, sources and the culture it comes from.
- Registered users add crafts with photos and a location (exact, or only the region), edit and delete their own, suggest a category, write one story per craft, report other users' crafts and stories, and can delete their account.
- Admins review reports (hide, unhide, delete, dismiss) and category suggestions (approve, rename, merge, reject) in the Django admin.
- The site starts with 13 sample crafts from 12 countries, with freely licensed, credited photos.

| | Completed | Partial | Not started | Dropped |
| --- | --- | --- | --- | --- |
| Functional requirements (31) | 28 | – | 3 (FR-18 to FR-20, all Could) | – |
| Non-functional requirements (13) | 11 | 1 (NFR-03) | – | 1 (NFR-01) |

Every Must requirement is completed: documented, tested and deployed. The full table, with links to the code, the tests and the page on the live site for each requirement, is in [RequirementStatus.md](../deliverables/RequirementStatus.md).

## 2. A five-minute tour

1. Open the site and zoom into a cluster on the map; open the **Anatolian kilim**. Its location is shown only as a region (a circle and "Van, Eastern Anatolia"), and its photo credit is under the photo.
2. In the filter row, choose **Textiles** and the colour **Red**, press **Apply**, then switch to the list.
3. Register, choose **Add craft**, fill in the form, click the map for the location, add a photo, and save. The craft is on the map at once.
4. On a sample craft, write a story; on another, report it as wrong information.
5. As staff, open the admin: the report is under Reports, and "Stone carving" (suggested with the Inuit carving) waits under Categories.

## 3. What changed since milestone 1, and why

The milestone 1 documents are kept unchanged; every change is recorded in the [SRS](../deliverables/SRS.md) (section 1) and the [design](../deliverables/Design.md).

**Added (FR-25 to FR-31, NFR-08 to NFR-13).** Writing the models (#17, #18) showed that one list of materials couldn't describe a knife with a steel blade and a walnut handle, that some crafts have details only they have, and that colour is something people want to filter by. So crafts got parts, attributes (details) and colours. Stories (#27) answered what two interviewees asked for: the people and the context behind an item, not only the object. Deleting an account, typing new materials, accessibility, security, error handling, deployment and the licensing of the sample content filled gaps that only showed up while building.

**Not built.** Comments, ratings and related crafts (FR-18 to FR-20) were all Could. Stories cover what the interviews wanted from comments, and the data for related crafts (technique, category, materials) is in place for later.

**Dropped.** NFR-01, "works on desktop and mobile browsers". The craft form with its four groups of rows and the map would need a real mobile design and testing on phones, and that time went into the features above. The pages keep Bootstrap's responsive grid, but phones are no longer promised or tested.

**Design.** The architecture was built as planned (one Django project, templates, the map as the only JavaScript part). The changes: a fourth app, `filestore`, that keeps photos in the database because the free host wipes its disk (TD-08); one filter function shared by the list and the map; the moderation and category logic in small service modules the admin calls; and three new technology decisions: Bootstrap from a CDN (TD-09), Render's free plan (TD-10) and a Docker image for running everything locally (TD-11). The ER diagram from milestone 1 hasn't been redrawn yet; the final relationships are listed in Design.md.

## 4. Testing

- **329 automated tests**, written issue by issue for each acceptance criterion, all passing on PostgreSQL. They cover the model rules, every view (status codes, permissions, what is and isn't in the page or the JSON), the error pages with `DEBUG=False`, the deployment settings, and a check that every URL of the site is in the API documentation. Coverage of the project's own code is 95% (statements and branches). The verbose output and the coverage report are in [deliverables/test-results/](../deliverables/test-results/).
- **Not covered by automated tests:** the JavaScript (the map, clustering, the location picker, the "add another" buttons), load times (so NFR-03 is partial), and phones (NFR-01 dropped). The JavaScript was checked by hand in the browser, with the keyboard and with the axe checker, for every issue that touched it.

Details: [TestPlan.md](../deliverables/TestPlan.md).

## 5. Deployment

The site runs on Render's free plan (TD-10), from a Blueprint in `render.yaml`: a gunicorn web service and a PostgreSQL database. Every push to `main` redeploys; the build runs the migrations and reloads the sample data if it's missing. HTTPS is enforced, with HSTS and secure cookies; the secret key exists only in Render's dashboard.

Two limits of the free plan matter for grading: the server sleeps after 15 minutes (the first visit takes about a minute), and **the free database expires on 30 December 2026**. Starting over takes a Blueprint sync and a redeploy; the steps are in the README. Locally, `docker compose up --build` runs the same site with the sample data.

## 6. Looking back

- **Writing the issue first paid off.** Every issue from #13 on had tasks and acceptance criteria before any code, and each one was a branch and a merge. When something failed, I knew exactly which issue and which criterion it belonged to.
- **Tests that pass are not the same as a feature that works.** In #21 all tests passed while a hidden story was still visible on the craft page; none of the tests had a hidden story. After that I checked every acceptance criterion by hand as well, and turned every manual find into a test.
- **The browser can hide your own work.** In #25 my error messages never appeared, because the browser's `required` check stopped the form first. I only found it by using the form like a user would.
- **Small details took the longest.** Finding sample photos with a licence I could actually verify took longer than some features; three crafts were dropped because I couldn't. Choosing a free host was the same: every option had a catch, and I picked the one whose catch (a database that expires) I could plan around.
- **My own environment caused some of the "bugs".** A package installed outside the virtual environment, a setting left in the terminal after a deployment command: both looked like code problems at first.


## 7. AI use in this period

I used one assistant, Claude, throughout. For the first models (#15 to #19) I asked for code and changed or rejected much of it; from #20 on I asked for an explanation of each issue first and then built it with its snippets and drafts, so my reliance was high there. The issues, the acceptance criteria, every decision, the tests I ran, the manual checks, the user tests, and all branches, commits and merges were mine. Several of its mistakes were caught by my checks (a crashing admin ordering, a float that broke a decimal field, a wrong reason for a field). Per issue, the details are in the [AI development log](../Documents/AI_Development_Log.md); the overview, including the final deliverables, is in [AI_USAGE.md](../deliverables/AI_USAGE.md).

## 8. Contributions

An individual project: every issue, branch, commit and merge is mine (cnblkGH). The timeline, what I built, a feature walked through end to end, and the problems I solved are in [IndividualContributions.md](../deliverables/IndividualContributions.md).
