# Milestone 1 – Requirements, Design and Plan

Project: **Indigenous Crafts Showcase**, SWE573 Software Development Practice

This document sums up the first milestone: how the requirements were found, how the system is designed, and the plan for building it. The details are in the linked documents in this folder; this file is the overview and the index.

## 1. Project summary

A web application where people can browse and share indigenous and handmade crafts from around the world. Every craft is one specific handmade item with its own page (what it is, who made it, how it was made, materials and tools, the culture it comes from) and a pin on a world map. Anyone can browse and search; registered users can add crafts; admins keep the content trustworthy through reports and moderation.

The problem it addresses: information about crafts is spread across museum archives, official heritage lists, shops and personal blogs. None of them combines a map, cultural background and contributions from ordinary people (see the elicitation notes).

## 2. Requirements

### 2.1 Elicitation

Two methods were used (issue #6, [elicitation_notes.md](elicitation_notes.md)):

- **Analysis of existing sites:** UNESCO's Intangible Cultural Heritage lists, the V&A and British Museum online collections, Google Arts & Culture and Etsy. The main finding: official sources are reliable but closed to contributions, open ones are not reliable about culture, and none of them puts crafts on a map with their background.
- **Interviews** with 4 people (a frequent traveller, someone who used to do embroidery, former classmate with no special interest in crafts, a former anthropology student), with the same 6 questions each.

These gave the main themes: map-first browsing for travellers, no login needed to look around, detailed craft pages with the cultural context, credit for makers, showing where information comes from, a way to report wrong content, and not exposing people's home locations.

### 2.2 Requirements

[Requirements.md](Requirements.md) (issue #7, later updated for the design):

| | Must | Should | Could | Total |
| --- | --- | --- | --- | --- |
| Functional (FR-01 to FR-24) | 12 | 8 | 4 | 24 |
| Non-functional (NFR-01 to NFR-07) | 4 | 3 | – | 7 |

Grouped as browsing and search, craft page, accounts and contributing, moderation, and "later" (comments, ratings, related crafts, all Could).

Changes made during the milestone, after decisions in the design phase:
- A craft is **one specific item**, not a whole craft tradition. This added the maker field (FR-21) and optional size and year made (FR-22).
- Users can **suggest new categories**, which admins approve, rename, merge or reject (FR-23, FR-24).

### 2.3 Use cases and user stories

[Use Cases & User Stories.md](Use%20Cases%20&%20User%20Stories.md) (issue #9):

- **3 actors:** visitor, registered user, admin. A user can do everything a visitor can.
- **18 user stories** (US-01 to US-18), each linked to its FR and priority. The Must stories have acceptance criteria. US-13 to US-15 are left for later.
- **10 use cases** (UC-01 to UC-10), each with an actor, preconditions, main flow, alternative flows and, where needed, a postcondition.

The open questions from this phase were all decided and recorded at the end of that document, for example: hidden crafts stay visible to their owner, closing one report closes all reports for the same craft, and country is a separate field. A use case diagram was not drawn, since the summary table already lists every actor and use case.

## 3. Design

### 3.1 Data model

[DataModel.md](DataModel.md) and [ER_Diagram.png](ER_Diagram.png) (issue #10):

- **7 entities:** User (Django's built-in), Craft, Category, Material, Photo, Source, Report.
- Every entity has a field table with Django types and whether the field is required.
- A mapping table shows where each requirement (FR-01 to FR-24, and the NFRs that affect the model) lives in the model.
- Rules that go beyond single fields are written down once:
  - **Location privacy (NFR-06):** the exact point is always stored, but a single `public_location()` method decides what is shown. Region-only crafts are rounded to about 10 km.
  - **Hidden crafts:** a `visible_to(user)` query used by every list, map and detail view.
  - **Reports:** closing one closes all open reports for the same craft.
  - **Category merging and rejecting.**
- Deleted accounts: their crafts are kept (shown as "deleted user"), their reports are deleted.

### 3.2 Architecture

[Architecture.md](Architecture.md) (issue #11):

- One Django project with server-rendered templates. The map is the only JavaScript part, and it loads its pins from one JSON view.
- **Three apps:** `craft1` (crafts and everything about them), `accounts` (register, log in, log out), `moderation` (reports and admin actions).
- **Cross-cutting rules**, each written in one place: permissions (login required / owner only / staff only), location privacy, photo handling and settings.

Technology decisions, each with context, alternatives and consequences:

| ID | Decision |
| --- | --- |
| TD-01 | Django instead of Flask |
| TD-02 | Django templates instead of a React frontend |
| TD-03 | PostgreSQL everywhere (development, tests, deployment), configured through `DATABASE_URL` |
| TD-04 | Leaflet with OpenStreetMap tiles, marker clustering for many pins |
| TD-05 | django-countries for the country field |
| TD-06 | The Django admin for moderation |
| TD-07 | A plain `JsonResponse` for the map data, no REST framework |
| TD-08 | Photos on disk in development and in the database when deployed, switched by one setting |

### 3.3 Wireframes

[wireframes/Wireframes.md](wireframes/Wireframes.md) (issue #12): simple low-fidelity wireframes for the three pages with real layout decisions:

1. **Home / map:** search in the header, a filter row, a full-page map with a pin popup.
2. **Craft page:** photos, a small map with the key facts, and the long text sections.
3. **Add / edit craft:** text fields on one side; the location picker with the exact / region-only choice, the photos and the sources on the other.

Login, register and list pages are standard and were not drawn. The admin side uses the Django admin.

## 4. Plan

### 4.1 Process

- Every piece of work is an issue. Issues have labels (task, backend, frontend, documentation, requirement, info/research, security, bug, accessibility...) and, from #13 on, a fixed format: related requirements or TDs, branch name, tasks and acceptance criteria.
- Each issue is done on its own branch, named `<issue number>-<short-name>`, and merged into `main` with `--no-ff`, so every issue shows up as one merge in the history. Commit messages mention the issue number.
- Issues and branches are kept locally for now. The GitHub side (milestones, branch protection, priority labels) will be set up later.

### 4.2 Done in this milestone

| Issue | Work | Output |
| --- | --- | --- |
| #5 | Decide the app concept and main features | README.md |
| #6 | Requirement elicitation (site analysis + interviews) | elicitation_notes.md |
| #7 | Requirements v0.1 | Requirements.md |
| #8 | Set up the project and run the empty site | Django project, home page with an empty map |
| #9 | Use cases and user stories | Use Cases & User Stories.md |
| #10 | Data model design | DataModel.md, ER diagram |
| #11 | Architecture and technology decisions | Architecture.md |
| #12 | Wireframes | wireframes/ |
| #13 | Fix wireframe image links | Wireframes.md |
| #14 | Switch to PostgreSQL and environment settings | settings read from `.env`, `docker-compose.yml`, `.env.example`, README setup steps |

Current state of the code: the site runs locally on PostgreSQL and shows the home page with an empty map. There are no models yet.

### 4.3 Next steps

Each step is its own issue and branch, with tests:

1. **#15 Craft models and admin:** all craft models from the data model, `public_location()`, `visible_to()`, the starter categories, admin pages and the first tests.
2. Craft page.
3. Map data (JSON) and pins with clustering.
4. Search, filters and the list view.
5. The `accounts` app: register, log in, log out.
6. Adding and editing crafts, with photos, the location picker and category suggestions.
7. The `moderation` app: reports and admin actions.
8. Photo storage in the database (TD-08). Needed only for deployment, so it comes last. The code rules for photos apply from the first model.

Open points: Deployment
