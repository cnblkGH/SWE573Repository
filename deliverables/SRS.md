# Software Requirements Specification

Project: **Indigenous Crafts Showcase**, SWE573 Software Development Practice

| | |
| --- | --- |
| Version | 1.0, the final version. It describes the system as built and deployed |
| Replaces | The milestone 1 requirements: [Requirements.md](../Documents/Requirements.md), [Use Cases & User Stories.md](../Documents/Use%20Cases%20&%20User%20Stories.md). The design is in [Design.md](Design.md) |
| Baseline | `main` at `bd8990e` (merge of #32, deployment) |
| Issue | #34 (final deliverables) |
| Deployed at | https://indigenous-crafts-uhi6.onrender.com |

The milestone 1 documents are kept unchanged, as the record of what was planned. Everything that changed since then is recorded here. Requirement IDs from milestone 1 are kept, so each requirement can be followed from the plan to the code; new requirements continue the numbering (FR-25 onward, NFR-08 onward).

Contents:

1. [Changes since milestone 1](#1-changes-since-milestone-1)
2. [Introduction](#2-introduction)
3. [Overall description](#3-overall-description)
4. [Functional requirements](#4-functional-requirements)
5. [Non-functional requirements](#5-non-functional-requirements)
6. [Use cases and user stories](#6-use-cases-and-user-stories)
7. [Design](#7-design)
8. [HTTP status codes](#8-http-status-codes)
9. [Traceability](#9-traceability)
10. [Verification](#10-verification)
11. [Sample data](#11-sample-data)
12. [AI use](#12-ai-use)
13. [Known limitations and future work](#13-known-limitations-and-future-work)

## 1. Changes since milestone 1

### 1.1 Version history

| Version | Milestone | What |
| --- | --- | --- |
| 0.1 | Milestone 1 | Requirements FR-01 to FR-24 and NFR-01 to NFR-07, use cases UC-01 to UC-10, user stories US-01 to US-18, data model, TD-01 to TD-08, wireframes ([Milestone1.md](../Documents/Milestone1.md)) |
| 1.0 | Final | Updated to the implemented and deployed system (#15 to #32, #34, #35) |

### 1.2 Summary

| Change | Functional | Non-functional |
| --- | --- | --- |
| Unchanged | 12: FR-01, FR-02, FR-04, FR-06, FR-08, FR-09, FR-10, FR-12, FR-15, FR-16, FR-21, FR-22 | 3: NFR-04, NFR-05, NFR-06 |
| Modified | 9: FR-03, FR-05, FR-07, FR-11, FR-13, FR-14, FR-17, FR-23, FR-24 | 3: NFR-02, NFR-03, NFR-07 |
| Added | 7: FR-25 to FR-31 | 6: NFR-08 to NFR-13 |
| Not started | 3: FR-18, FR-19, FR-20 (all Could) | None |
| Dropped | None | 1: NFR-01 (mobile) |

Status in release 1.0: 28 of 31 functional requirements completed, 3 not started (FR-18 to FR-20, all Could); 11 of 13 non-functional requirements completed, 1 partial (NFR-03), 1 dropped (NFR-01). Every Must requirement is completed.

Every requirement from milestone 1 is still listed below with its status; none was removed without a note.

### 1.3 Why the requirements changed

- **A craft needed more structure than one list of materials.** While writing the models (#17, #18) it became clear that many items are made of parts with different materials (a knife with a steel blade and a wooden handle), that some crafts have details only they have (knots per cm², the type of kiln), and that colour is something people filter by. This added parts, attributes and colours (FR-25 to FR-27) and changed the filters (FR-03, FR-05).
- **The elicitation asked for the people behind the crafts.** The interviews (P2, P4 in [elicitation_notes.md](../Documents/elicitation_notes.md)) wanted credit for contributors and the culture and community, not only the object. Comments (FR-18) would have been short reactions; stories (FR-28) let a user write what a craft means to them, one story per user per craft. Stories are user content, so they can be reported and hidden like crafts (FR-29).
- **Gaps found while building.** Milestone 1 didn't say what happens to a user's data when they leave (FR-30), how new materials get into the shared list (FR-31), what an admin does with a hidden craft that turns out to be fine (FR-17, unhide), or what visitors see when something fails (NFR-10).
- **Deployment.** Putting the site online added requirements for security settings, configuration and keeping photos across redeploys (NFR-09, NFR-11), and for the licensing of the sample content shown on the public site (NFR-12).
- **Scope.** The site was built and tested for desktop browsers. Making every page work well on a phone (the map, the long craft form with its formsets) would have needed time that went to the features above, so NFR-01 was dropped (section 5).

### 1.4 Changes in detail

| ID | Change | What changed | Why | Issues |
| --- | --- | --- | --- | --- |
| FR-03 | Modified | Colour added as a filter. The material filter also finds materials used only in a part | Parts and colours were added (FR-25, FR-26) | #23 |
| FR-05 | Modified | Same as FR-03, since the map uses the same filters | FR-05 says the map and the search agree | #23 |
| FR-07 | Modified | Every photo needs alt text; at most 10 photos per craft | Accessibility (NFR-08); keeps the database small (TD-08) | #25 |
| FR-11 | Modified | Email is required and unique (any case); Django's password rules; users can log out | Stated what "register and log in" means | #24, #32 |
| FR-13 | Modified | Crafts of deleted users can only be changed by admins | Needed once FR-30 was added | #25 |
| FR-14 | Modified | The location can also be set without a mouse ("Use the map centre") | Keyboard use (NFR-08) | #25 |
| FR-17 | Modified | Admins can also dismiss reports and unhide items; one action closes all open reports on the same item; hidden items show the reason to their owner | Written down from UC-09 and the open questions of milestone 1 | #28 |
| FR-23 | Modified | Suggesting a name that exists as approved uses that category; a pending one is reused; a rejected one is refused | Avoids duplicate suggestions | #26 |
| FR-24 | Modified | Rejecting moves the crafts to an approved category and keeps the name as rejected; approved categories and "Other" can't be merged or rejected | No craft may be left with a rejected category | #29 |
| FR-18 | Not started | Comments | Stories (FR-28) cover the need from the interviews (P1, P4) in a more useful way; comments would also need their own moderation | – |
| FR-19 | Not started | Ratings | Could; not needed for the core workflow | – |
| FR-20 | Not started | Related crafts | Could; `technique`, `category` and `with_material()` are in place for it (section 13) | – |
| FR-25 to FR-31 | Added | Colours, parts, attributes, stories, reporting stories, deleting an account, new materials | See 1.3 | see section 4 |
| NFR-01 | Dropped | "Works on desktop and mobile browsers" | Scope, see 1.3 and section 5 | – |
| NFR-02 | Modified | Also: Django's four password validators | A weak password is a bigger risk than plain-text storage once the site is public | #24, #32 |
| NFR-03 | Modified | The first request after the free host wakes up is excluded | The free web service sleeps after 15 minutes (TD-10) | #32 |
| NFR-07 | Modified | Photos are also resized to at most 1600 px and stored as JPEG | Photos are stored in the database when deployed (TD-08) | #25, #30 |
| NFR-08 to NFR-13 | Added | Accessibility, security, error handling, deployment, content licensing, testing | See 1.3 | see section 5 |

### 1.5 Open points from milestone 1

| Open point | Resolution |
| --- | --- |
| Where to deploy, and whether the free database expires or is small ([Architecture.md](../Documents/Architecture.md)) | Render, free web service and free PostgreSQL (TD-10). The database expires 30 days after it is created; the sample data is reloaded automatically when a new one is created |
| Whether the reporter is notified | Not notified. Reports have a status, and the reporter can report again once a report is closed |
| A use case diagram | Still not drawn; the table in section 6 lists every actor and use case |

## 2. Introduction

### 2.1 Purpose

This document specifies what Indigenous Crafts Showcase does and how well it has to do it, and records how the requirements changed between milestone 1 and the final system. It is the reference for checking the deployed site against what was asked for.

### 2.2 Scope

A web application where people browse and share indigenous and handmade crafts from around the world. Each craft is one specific handmade item, with its own page and a pin on a world map. Visitors browse, search and filter without an account. Registered users add crafts with photos and a location, write their own stories about crafts, and report wrong or inappropriate content. Admins review reports and category suggestions in the Django admin.

Not in scope: comments, ratings, related crafts, email (verification, password reset), a mobile layout, and an API for other applications.

### 2.3 Definitions

| Term | Meaning |
| --- | --- |
| Craft | One specific handmade item (not a whole tradition), with a page and a pin on the map |
| Maker | The person who made the item. Optional, given by name, does not need an account |
| Contributor | The registered user who added the craft. Shown as "deleted user" after the account is deleted |
| Part | A part of a craft with its own materials, e.g. the blade and the handle of a knife. Only listed when its materials differ from the craft's |
| Attribute | An extra name/value detail only some crafts have, e.g. "Knots per cm²: 36". Shown, not filtered |
| Colour | One of 14 fixed colours a craft can be tagged with, so it can be filtered |
| Story | A registered user's own text about a craft. One per user per craft |
| Report | A user's flag on a craft or a story they think is wrong or inappropriate, with a reason |
| Pending category | A category suggested by a user. Its crafts show under "Other" until an admin approves it |
| Region only | A location setting: the exact point is stored, but only a point rounded to about 10 km and the region name are shown |
| Hidden | Hidden by an admin: visible only to its owner (with the reason) and to staff |

### 2.4 Stakeholders

People interested in crafts and travellers (interviews P1, P3), people who make or know crafts and want to share them (P2), people who care about the cultural context and about sources (P4), the admins who moderate, and the course instructor.

## 3. Overall description

### 3.1 User classes

| Class | What they can do |
| --- | --- |
| Visitor | Browse the map and the list, search and filter, open craft pages with their stories. Asked to log in for anything else |
| User | Everything a visitor can, plus: add crafts and edit or delete their own; write, edit and delete their own story on any craft they can see; report other users' crafts and stories; suggest a category; delete their account |
| Admin | A user with `is_staff`. Everything a user can, plus the Django admin: review reports (hide, unhide, delete, dismiss), review category suggestions (approve, rename, merge, reject), see hidden content |

### 3.2 Assumptions

- Users have a modern desktop browser with JavaScript (the map needs it; the forms work without it).
- Contributors publish directly, without approval first. Accuracy is kept through reports and admin review (FR-16, FR-17, FR-29).
- Contributors write their own text and use photos they may share. The site does not check facts before publishing.

### 3.3 Constraints

- Built by one student within the course timeline.
- Free hosting (TD-10): the web service sleeps after 15 minutes without visitors, and the free database is deleted 30 days after it is created.
- No email service, so there is no email verification or password reset.
- Map tiles from OpenStreetMap, with its usage policy and attribution (TD-04).
- Desktop browsers only (NFR-01 dropped).

## 4. Functional requirements

Priority: Must, Should, Could. Change: compared with [Requirements.md](../Documents/Requirements.md). Status in release 1.0: **Completed** (documented, tested and deployed), **Partial**, **Not started**, or **Dropped**. The links to the code, the tests and the deployed pages for each requirement are in [RequirementStatus.md](RequirementStatus.md).

### 4.1 Browsing and search

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-01 | Visitors can browse crafts without an account. | Must | Unchanged | Completed |
| FR-02 | Visitors can search crafts by name (part of the name, any case). | Must | Unchanged | Completed |
| FR-03 | Visitors can filter crafts by country, category, material and colour. The material filter also finds materials used in a part. Crafts with a pending category are found under "Other". | Should | Modified | Completed |
| FR-04 | Crafts are shown as pins on a map; clicking a pin opens a short preview with a link to the craft page. | Must | Unchanged | Completed |
| FR-05 | The map can be filtered with the same filters as the search (FR-03), and shows the same crafts as the list. | Should | Modified | Completed |

### 4.2 Craft page

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-06 | Each craft has a page with: name, description, maker, how it was made, materials and tools, culture / community, category, country and location. | Must | Unchanged | Completed |
| FR-07 | A craft page shows at least one photo. Every photo has alt text. | Must | Modified | Completed |
| FR-08 | A craft can have more than one photo (up to 10). | Should | Unchanged | Completed |
| FR-09 | A craft page shows who added it and when. | Must | Unchanged | Completed |
| FR-10 | A contributor can add sources (a link, a description, or both) to a craft. | Should | Unchanged | Completed |
| FR-21 | The maker of a craft can be given by name (optional). The maker does not need an account and can be different from the contributor. | Should | Unchanged | Completed |
| FR-22 | A craft can have optional item details: size / dimensions and approximate year made (not in the future). | Could | Unchanged | Completed |
| FR-25 | A craft can be tagged with colours from a fixed list of 14 (including multicolour). The craft page shows them as named swatches. | Should | Added | Completed |
| FR-26 | A craft can list parts, each with a name and its own materials. Part names are unique per craft (any case). | Should | Added | Completed |
| FR-27 | A craft can have up to 20 attributes (name up to 50 characters, value up to 200, both text, no name twice), shown on the craft page. | Could | Added | Completed |

### 4.3 Accounts and contributing

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-11 | Users can register (username, email, password), log in and log out. The email is required and can't be used by two accounts (any case). Passwords must pass Django's password rules. | Must | Modified | Completed |
| FR-12 | Logged in users can add a new craft. | Must | Unchanged | Completed |
| FR-13 | Users can edit or delete only the crafts they added. Crafts whose contributor deleted their account can only be changed by admins. | Must | Modified | Completed |
| FR-14 | When adding a craft, the user picks the location on a map, with a mouse or with the keyboard. | Must | Modified | Completed |
| FR-15 | The user can choose to show only the region / city instead of the exact location. | Should | Unchanged | Completed |
| FR-23 | When adding or editing a craft, a user can suggest a new category if none fits. It is saved as pending. A name that already exists as approved is used directly, a pending one is reused, a rejected one is refused. | Should | Modified | Completed |
| FR-28 | Logged in users can write one story about any craft they can see, and edit or delete their own story. Stories are shown on the craft page with the author and date, as plain text (up to 3000 characters). | Should | Added | Completed |
| FR-30 | Users can delete their account after entering their password. Their crafts stay and show "deleted user"; their stories and reports are deleted. | Should | Added | Completed |
| FR-31 | When adding or editing a craft or a part, a user can type materials that aren't in the list yet. A name that already exists in any case uses the existing material. | Should | Added | Completed |

### 4.4 Moderation

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-16 | Logged in users can report a craft as wrong or inappropriate, with a reason (wrong information, inappropriate, copyright, other) and an optional comment. Not their own craft, and only once while their report is open. | Must | Unchanged | Completed |
| FR-17 | Admins can see the reports and hide, unhide, delete or dismiss the reported item. One action closes every open report on the same item. The owner of a hidden item sees it with the reason; everyone else gets "not found". | Must | Modified | Completed |
| FR-24 | Admins can approve, rename, merge or reject suggested categories. Only approved categories appear in the category list and filters. Rejecting moves the crafts to an approved category. Approved categories and "Other" can't be merged or rejected. | Should | Modified | Completed |
| FR-29 | Logged in users can report another user's story in the same way as a craft (FR-16), and admins handle story reports and hide or unhide stories in the same way (FR-17). | Should | Added | Completed |

### 4.5 Not started

| ID | Requirement | Priority | Status | Reason |
| --- | --- | --- | --- | --- |
| FR-18 | Users can comment on crafts. | Could | Not started | Replaced in practice by stories (FR-28). See section 13 |
| FR-19 | Users can rate crafts. | Could | Not started | Not needed for the core workflow |
| FR-20 | A craft page shows related crafts (same technique or category in other places). | Could | Not started | Future work, the data for it is in place. See section 13 |

## 5. Non-functional requirements

| ID | Category | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- | --- |
| NFR-01 | Usability | Works on desktop and mobile browsers. | – | Dropped | Dropped: the site is built and tested for desktop browsers. The pages keep Bootstrap's responsive grid (TD-09), but working on phones is not promised or tested |
| NFR-02 | Security | Passwords are not stored as plain text (Django's hashing), and must pass Django's four password validators (similarity, length, common passwords, numeric only). | Must | Modified | Completed |
| NFR-03 | Performance | Search results and the map load in under 2 seconds with around 100 crafts, not counting the first request after the free host wakes up. | Should | Modified | Partial: the list, the map data and the craft page use a fixed number of database queries whatever the number of crafts (tested), photos are resized and cached for a year; load times were not measured |
| NFR-04 | Usability | The map stays readable when there are many pins (clustering). | Should | Unchanged | Completed |
| NFR-05 | Correctness | Required fields are validated on the server before a craft is saved. | Must | Unchanged | Completed |
| NFR-06 | Privacy | An exact location is never shown if the contributor chose region only (FR-15): not in the page, not in the map data, not in the page source. | Must | Unchanged | Completed |
| NFR-07 | Security | Uploaded photos are limited in size (5 MB) and type (jpg, png), and are resized to at most 1600 px and stored as JPEG. | Should | Modified | Completed |
| NFR-08 | Accessibility | Every photo has alt text; every form field has a label; errors are listed at the top of the form, linked to their fields and announced; everything works with the keyboard, with a visible focus outline and a "skip to content" link; text colours meet WCAG AA contrast ([StyleGuide.md](../Documents/StyleGuide.md)); the axe checker shows no serious issues on the pages checked. | Should | Added | Completed |
| NFR-09 | Security | Every form has CSRF protection and every change is a POST; owner and staff checks on the server; user text is always escaped (also in the map popups); uploaded files are checked, get random names, and only images are served, with `nosniff`; on the server: HTTPS only, HSTS, secure cookies; secrets only in environment variables, never in the repository. | Must | Added | Completed |
| NFR-10 | Reliability | Errors show a page in the site's style that says what happened and where to go next, without technical details; unexpected errors are written to the log with their traceback. | Should | Added | Completed |
| NFR-11 | Deployment | The site runs at a public HTTPS address. Everything that differs from development comes from environment variables. Uploaded photos survive redeploys and restarts. The setup can be re-created from the repository (`render.yaml`), and the whole site runs locally with one `docker compose up`. | Must | Added | Completed |
| NFR-12 | Content | The sample content is written for this project, and every sample photo is our own or freely licensed (CC0, public domain, CC BY, CC BY-SA), credited on the craft page and in [CREDITS.md](../CREDITS.md). | Must | Added | Completed |
| NFR-13 | Maintainability | Every issue comes with automated tests, run against PostgreSQL like the deployed site; all tests pass before a merge into `main`. | Must | Added | Completed |

## 6. Use cases and user stories

The use cases and user stories from milestone 1 stay as they are in [Use Cases & User Stories.md](../Documents/Use%20Cases%20&%20User%20Stories.md), with these changes.

### 6.1 Use cases

| ID | Name | Actor | Requirements | Change |
| --- | --- | --- | --- | --- |
| UC-01 | Browse crafts on the map | Visitor | FR-01, FR-04 | Unchanged |
| UC-02 | Search and filter crafts | Visitor | FR-02, FR-03, FR-05 | Colour added as a filter |
| UC-03 | View craft details | Visitor | FR-06 to FR-10, FR-25 to FR-28 | The page also shows colours, parts, attributes and stories |
| UC-04 | Register | Visitor | FR-11 | Email required and unique |
| UC-05 | Log in / log out | User | FR-11 | Unchanged |
| UC-06 | Add a craft | User | FR-12, FR-14, FR-15, FR-23, FR-25 to FR-27, FR-31 | Optional colours, parts, attributes and new materials in step 3 |
| UC-07 | Edit or delete own craft | User | FR-13 | Unchanged |
| UC-08 | Report a craft or a story | User | FR-16, FR-29 | Also for stories |
| UC-09 | Review reports | Admin | FR-17, FR-29 | Also for stories; unhide added |
| UC-10 | Review category suggestions | Admin | FR-23, FR-24 | Unchanged |
| UC-11 | Write, edit or delete a story | User | FR-28 | Added |
| UC-12 | Delete account | User | FR-30 | Added |

#### UC-11 Write, edit or delete a story

**Actor:** User. **Precondition:** logged in, and the craft is visible to the user.

1. User opens a craft page and clicks "Write a story" ("Edit your story" if they already have one).
2. System shows the story form, empty or with their story.
3. User writes or changes the text and saves.
4. System saves the story and shows the craft page at the story, with a message.

- 1a. Not logged in: the page shows "Log in to write a story"; after logging in the user comes back.
- 3a. Empty text, only spaces or more than 3000 characters: the form shows the error and keeps the text.
- 4a. The story was hidden by an admin: it stays hidden after editing, and the form says so and why.
- Delete: user clicks "Delete" on their story, confirms, and the story is removed.

#### UC-12 Delete account

**Actor:** User. **Precondition:** logged in.

1. User opens "Delete account" from the account menu.
2. System asks for the password.
3. User enters it and confirms.
4. System logs the user out, deletes the account with its stories and reports, keeps their crafts as "deleted user", and shows the home page with a message.

- 3a. Wrong password: the form shows an error and nothing is deleted.

### 6.2 New user stories

| ID | Story | Requirement | Priority |
| --- | --- | --- | --- |
| US-19 | As a visitor, I want to filter crafts by colour, so that I can find crafts that look a certain way. | FR-03, FR-25 | Should |
| US-20 | As a user, I want to list the parts of a craft with their own materials, so that a mixed-material item is described correctly. | FR-26 | Should |
| US-21 | As a user, I want to add details that only my craft has, so that nothing important is left out. | FR-27 | Could |
| US-22 | As a user, I want to write my own story about a craft, so that I can share what it means to me or where I know it from. | FR-28 | Should |
| US-23 | As a user, I want to report a story that is wrong or offensive, so that admins can check it. | FR-29 | Should |
| US-24 | As a user, I want to delete my account, so that my personal content is removed when I leave. | FR-30 | Should |

## 7. Design

The final data model (every entity and what changed since milestone 1), the architecture with its changes, and the technology decisions TD-01 to TD-11 are in [Design.md](Design.md).

## 8. HTTP status codes

The site uses 200, 302, 400, 403 (including the CSRF page), 404, 405 and 500. When each one is returned and what the visitor sees is in [StatusCodes.md](../Documents/StatusCodes.md); every row there is covered by tests. The status codes of each endpoint are also in the API documentation ([openapi.yaml](openapi.yaml), shown at `/api/docs/`). 401 and 429 are not used: the site redirects to the login page instead of 401, and has no rate limiting (section 13).

## 9. Traceability

### 9.1 Elicitation to requirements

From [elicitation_notes.md](../Documents/elicitation_notes.md) (site analysis and interviews P1 to P4):

| Finding | Source | Requirements |
| --- | --- | --- |
| Browse without an account | P3 | FR-01 |
| A map is the main thing for travellers | P1 | FR-04, FR-05, NFR-04 |
| Search and filters, too many pins are confusing | P3 | FR-02, FR-03, FR-05, FR-25, NFR-04 |
| How it's made, materials, culture and community | P2, P4, site analysis | FR-06, FR-26, FR-27 |
| Several photos | P2 | FR-07, FR-08 |
| Credit for the people involved | P2 | FR-09, FR-21 |
| Show where information comes from | P4 | FR-09, FR-10 |
| Users add and edit their own crafts | P2 | FR-12, FR-13, FR-14 |
| Don't expose where people live or work | Milestone 1 decision | FR-15, NFR-06 |
| Report wrong or inappropriate content, admins review | P2, P4, site analysis | FR-16, FR-17, FR-29 |
| Personal context, not just the object | P4 | FR-28 |
| Worried about photos being copied | P2 | NFR-12 (licensing of the sample photos); contributors' photos are not protected beyond this |
| Comments and ratings | P1 | FR-18, FR-19 (not started), FR-28 |
| Related crafts (same technique elsewhere) | P4 | FR-20 (not started) |

### 9.2 Requirements to issues and tests

| Requirement | Issues | Tests |
| --- | --- | --- |
| FR-01, FR-02, FR-03, FR-04, FR-05, FR-25 (filter) | #21, #22, #23 | `craft1/tests.py` |
| FR-06, FR-09, FR-21, FR-22 | #15, #21, #25 | `craft1/tests.py`, `craft1/test_craft_form.py` |
| FR-07, FR-08, NFR-07 | #15, #21, #25, #30 | `craft1/test_craft_form.py`, `filestore/tests.py` |
| FR-10, FR-25, FR-26, FR-27, FR-31 | #17, #18, #21, #26 | `craft1/tests.py`, `craft1/test_craft_form_extras.py` |
| FR-11, FR-30, NFR-02 | #24, #32 | `accounts/tests.py`, `config/test_deploy.py` |
| FR-12, FR-13, FR-14, FR-15, NFR-05, NFR-06 | #15, #21, #22, #25 | `craft1/tests.py`, `craft1/test_craft_form.py` |
| FR-16, FR-17, FR-29 | #19, #28 | `moderation/tests.py`, `moderation/test_report_views.py`, `moderation/test_admin.py` |
| FR-23, FR-24 | #26, #29 | `craft1/test_craft_form_extras.py`, `craft1/test_category_review.py` |
| FR-28 | #19, #21, #27 | `craft1/tests.py`, `craft1/test_stories.py` |
| NFR-03, NFR-04 | #21, #22, #23 | `craft1/tests.py` (query counts); clustering checked by hand |
| NFR-08 | #20 to #29, #35 | Labels and error summaries in the form tests; axe checks by hand |
| NFR-09 | #22, #24, #25, #27, #28, #30, #32 | Owner, staff, CSRF, escaping and file tests in the files above; `config/test_deploy.py` |
| NFR-10 | #35 | `config/tests.py` |
| NFR-11 | #30, #32, #34 | `filestore/tests.py`, `config/test_deploy.py`; the checks on the deployed site and with Docker in [TestPlan.md](TestPlan.md) |
| NFR-12 | #31 | `craft1/test_sample_data.py`; [CREDITS.md](../CREDITS.md) |
| NFR-13 | all | `python manage.py test` |

## 10. Verification

How the requirements were tested, the results of the automated tests (with the verbose output and the coverage report) and of the user tests are in [TestPlan.md](TestPlan.md). In short: every issue from #15 on added Django tests for its acceptance criteria, run against PostgreSQL; the full suite also passes with `DEBUG=False`; the deployed site and the Docker setup were checked by hand; user tests were run on the deployed site.

## 11. Sample data

`python manage.py load_sample_data` ([README.md](../README.md), section "Sample data") loads 13 crafts from 12 countries on six continents, with 15 photos, so the deployed site has content from the first visit. `build.sh` runs it on every deploy; running it again adds nothing, and `--remove` deletes only what it added.

- The texts were written for this project, short and factual.
- Together the crafts show every feature at least once: region-only locations, a maker's name, parts, attributes, colours, several photos, sources, stories, an open report and a pending category suggestion.
- The sample contributors have usernames starting with `sample-` and no usable password, so nobody can log in as them.
- Every photo is freely licensed (CC0, public domain, CC BY, CC BY-SA) from Wikimedia Commons, has alt text, and shows its author and license as the caption. The full list with sources is in [CREDITS.md](../CREDITS.md) (NFR-12).

## 12. AI use

How an AI assistant was used during the project, for which tasks, how much I relied on it and how its output was checked is in [AI_USAGE.md](AI_USAGE.md).

## 13. Known limitations and future work

| Item | Now | Next step |
| --- | --- | --- |
| Password reset and email verification | No email service; a user who forgets their password needs an admin | Configure an email service, then Django's password reset views and a verification link |
| Rate limiting | None; registration, login and reports can be sent as often as wanted | Limit login attempts and reports per user and per IP |
| Comments (FR-18) | Stories cover the personal context | Short comments with the same reporting as stories, if users ask for them |
| Ratings (FR-19) | Not started | Only if there are enough crafts and users for ratings to mean something |
| Related crafts (FR-20) | Not started | Use `technique`, `category` and `with_material()` to show crafts with the same technique or material from other countries |
| Mobile (NFR-01) | Desktop only | A layout for the craft form and the map on small screens, then testing on phones |
| Search | Names only | Also search the description, culture and technique, e.g. with PostgreSQL full-text search |
| Hosting | The free database is deleted after 30 days, no backups, the app sleeps | A paid database or one that doesn't expire, with backups |
| Photo storage | In the database (TD-08), which fills a small free database quickly | Object storage as a third `MEDIA_STORAGE` value |
| Reporters | Not notified when their report is handled | A notification or an email once email is set up |
