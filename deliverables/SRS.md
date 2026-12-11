# Software Requirements Specification

Project: **Indigenous Crafts Showcase**, SWE573 Software Development Practice

| | |
| --- | --- |
| Version | For v0.9 pre-release (the final milestone). It describes the system as built and deployed at the final code submission |
| Replaces | The milestone 1 requirements: [Requirements.md](../Documents/Requirements.md), [Use Cases & User Stories.md](../Documents/Use%20Cases%20&%20User%20Stories.md). The design is in [Design.md](Design.md) |
| Baseline | `main` at the final code submission, 6 December 2026 (after #57 and the final sample data) |
| Issues | #34 (deliverables); #36 to #40 (MVP preparation); #41 to #57 (final milestone) |
| Dates | MVP presentation 1 December 2026; final code submission 6 December; final presentation 8 December; final report 11 December |
| Deployed at | https://indigenous-crafts-uhi6.onrender.com |

The milestone 1 documents are kept unchanged, as the record of what was planned. Everything that changed since then is recorded here. Requirement IDs from milestone 1 are kept, so each requirement can be followed from the plan to the code; new requirements continue the numbering (FR-25 onward, NFR-08 onward). FR-34 to FR-48, and the changes to FR-18 to FR-20, were decided after the feedback at the MVP presentation on 1 December 2026 and built for the final code submission; FR-49 was added while building them.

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
| 1.0 | Milestone 2 | Updated to the implemented and deployed system (#15 to #32, #34, #35) |
| 1.1 | MVP milestone review (1 December 2026) | Demo preparation (#36 to #40): contributor names, material merging, the welcome section, clearing a photo row. Requirements planned after the demo feedback: FR-34 to FR-48, and FR-18 to FR-20 changed and planned |
| 1.2 | Final milestone (6 December 2026) | FR-18 to FR-20 and FR-34 to FR-48 built (#41 to #57); FR-49 (material groups) added; FR-02, FR-03, FR-09, FR-17, FR-22, FR-29, FR-30, FR-32 updated to what was built; the final sample data |

### 1.2 Summary

| Change | Functional | Non-functional |
| --- | --- | --- |
| Unchanged | 8: FR-01, FR-04, FR-06, FR-10, FR-12, FR-15, FR-16, FR-21 | 3: NFR-04, NFR-05, NFR-06 |
| Modified | 16: FR-02, FR-03, FR-05, FR-07, FR-08, FR-09, FR-11, FR-13, FR-14, FR-17, FR-18, FR-19, FR-20, FR-22, FR-23, FR-24 | 3: NFR-02, NFR-03, NFR-07 |
| Added | 25: FR-25 to FR-49 (FR-29, FR-30 and FR-32 extended in the final milestone) | 6: NFR-08 to NFR-13 |
| Dropped | None | 1: NFR-01 (mobile) |

Status now: all 49 functional requirements completed; 11 of 13 non-functional requirements completed, 1 partial (NFR-03, load times not measured), 1 dropped (NFR-01).

Every requirement from milestone 1 is still listed below with its status; none was removed without a note.

### 1.3 Why the requirements changed

- **A craft needed more structure than one list of materials.** While writing the models (#17, #18) it became clear that many items are made of parts with different materials (a knife with a steel blade and a wooden handle), that some crafts have details only they have (knots per cm², the type of kiln), and that colour is something people filter by. This added parts, attributes and colours (FR-25 to FR-27) and changed the filters (FR-03, FR-05).
- **The elicitation asked for the people behind the crafts.** The interviews (P2, P4 in [elicitation_notes.md](../Documents/elicitation_notes.md)) wanted credit for contributors and the culture and community, not only the object. Comments (FR-18) would have been short reactions; stories (FR-28) let a user write what a craft means to them, one story per user per craft. Stories are user content, so they can be reported and hidden like crafts (FR-29).
- **Gaps found while building.** Milestone 1 didn't say what happens to a user's data when they leave (FR-30), how new materials get into the shared list (FR-31), what an admin does with a hidden craft that turns out to be fine (FR-17, unhide), or what visitors see when something fails (NFR-10).
- **Deployment.** Putting the site online added requirements for security settings, configuration and keeping photos across redeploys (NFR-09, NFR-11), and for the licensing of the sample content shown on the public site (NFR-12).
- **Demo preparation (#36 to #40).** Getting ready for a customer-facing demo showed that usernames read badly next to real crafts (FR-09), that typed materials create duplicates that only an admin can clean up (FR-32), that a first-time visitor needs to be told what the site is (FR-33), and that a photo row started by mistake couldn't be undone (FR-08).
- **Demo feedback (MVP presentation, 1 December 2026).** The class asked for a search that finds a craft by anything on its page, sizes with units instead of text, a more precise year made, explanations of techniques, tools and materials, and a community around the crafts: profiles, following, a feed, comments and a way to appreciate a craft. These became FR-34 to FR-48 and raised FR-18 to FR-20 from Could to Must or Should. Star ratings were replaced by appreciation (FR-19), because rating someone's cultural heritage reads badly. Tags, attributes on parts, category-specific details and searching near the user or by place name were considered and left out (section 13).
- **Scope.** The site was built and tested for desktop browsers. Making every page work well on a phone (the map, the long craft form with its formsets) would have needed time that went to the features above, so NFR-01 was dropped (section 5).
- **Building the final milestone (#41 to #57).** Writing descriptions for the glossary showed that many materials are kinds of one broader material (five woods, alpaca wool), and that a visitor filtering by "Wood" expects all of them; this became FR-49, material groups. The search (FR-34) had to cover what the other issues added (measurements, the date made, techniques and tools). Banning (FR-47) needed a place for the reason and for messages from banned users, because the site sends no email. The details of each change are in section 1.4.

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
| FR-08 | Modified | A new photo row can be cleared before saving ("Remove photo"); a saved photo is removed with "Remove this photo" | A row started by mistake couldn't be undone without reloading the form | #39 |
| FR-09 | Modified | The contributor and story authors are shown by their full name if they have one, otherwise by username | A customer-facing site reads better with real names | #36 |
| FR-18 | Modified | Comments, now Must, reportable and hideable like stories | Asked for in the demo feedback; stories stay for personal context | #49 |
| FR-19 | Modified | Appreciating a craft instead of star ratings, now Should | Asked for in the demo feedback; star ratings on cultural heritage read badly | #51 |
| FR-20 | Modified | Related crafts by technique, tools, material or country, now Should | Better matches once techniques and tools are shared lists (FR-38) | #54 |
| FR-02 | Modified | Covered by the full search of FR-34; the name still ranks first | The search finds a craft by anything on its page | #42 |
| FR-03 | Modified | The material filter also finds the kinds of a broader material | Material groups (FR-49) | #46 |
| FR-09 | Modified | The contributor's name links to their profile | Profiles (FR-40) | #47 |
| FR-17 | Modified | Comments are moderated the same way; the owner is told in their activity when their content is hidden or shown again; admins can also ban users (FR-47) | Comments, activity and banning were added | #49, #52, #57 |
| FR-22 | Modified | The size is "Size notes" next to the measurements (FR-36); the year made is replaced by FR-37 | Measurements and dates with a precision | #44, #45 |
| FR-29, FR-30 | Extended | Comments can be reported like stories; deleting an account also deletes its comments, follows, appreciations, collections and activity | New user content in the final milestone | #49 to #53 |
| FR-32 | Extended | Techniques and tools are merged the same way; merging materials keeps their groups | Shared lists for techniques and tools (FR-38) | #46 |
| FR-25 to FR-31 | Added | Colours, parts, attributes, stories, reporting stories, deleting an account, new materials | See 1.3 | see section 4 |
| FR-32, FR-33 | Added | Merging duplicate materials; the welcome section on the home page | Demo preparation, see 1.3 | #37, #38 |
| FR-34 to FR-48 | Added | Search, searchable filters, measurements, year made, shared techniques and tools, glossary, profiles, following, feed, activity, collections, map-area search, banning users, themed admin | Demo feedback, see 1.3 | #42 to #57 |
| FR-49 | Added | Material groups | Found while writing the glossary, see 1.3 | #46 |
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
| Star ratings or appreciation (demo feedback) | Appreciation, one per user per craft (FR-19) |
| How far location search goes (demo feedback) | Only the visible map area (FR-46); no "near me" and no place names |
| The date of the final milestone | Final code submission on 6 December 2026, final presentation on 8 December, final report on 11 December. Everything planned (FR-18 to FR-20, FR-34 to FR-48) was built; nothing had to be cut |

## 2. Introduction

### 2.1 Purpose

This document specifies what Indigenous Crafts Showcase does and how well it has to do it, and records how the requirements changed between milestone 1 and the final system. It is the reference for checking the deployed site against what was asked for.

### 2.2 Scope

A web application where people browse and share indigenous and handmade crafts from around the world. Each craft is one specific handmade item, with its own page and a pin on a world map. Visitors browse, search and filter without an account. Registered users add crafts with photos and a location, write their own stories about crafts, and report wrong or inappropriate content. Search finds a craft by anything on its page, and the map can be limited to the area on screen. Craft pages have measurements with units, a date made with its precision, techniques, tools and materials with short explanations, and related crafts. A community layer sits on top: profiles, following people and crafts, a feed, comments, appreciation, collections and activity for owners. Admins review reports and category suggestions, merge duplicate materials, techniques and tools, and ban users in the Django admin, themed in the site's colours.

Not in scope: email (verification, password reset), a mobile layout, an API for other applications, star ratings, tags, attributes on parts, category-specific details, and searching near the user or by place name.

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
| Report | A user's flag on a craft, a story or a comment they think is wrong or inappropriate, with a reason |
| Pending category | A category suggested by a user. Its crafts show under "Other" until an admin approves it |
| Region only | A location setting: the exact point is stored, but only a point rounded to about 10 km and the region name are shown |
| Hidden | Hidden by an admin: visible only to its owner (with the reason) and to staff |
| Contributor name | The user's full name if they have one, otherwise their username |
| Measurement | A size or weight of a craft with its kind (length, width, height, depth, diameter, weight), a number, a unit and whether it is approximate |
| Date made | When the item was made: an exact year, around a year, between two years, a century, or unknown |
| Glossary entry | A technique, tool or material from the shared lists, with an optional short description |
| Material group | A broader material (Wood) and its kinds (Spruce, Birch wood); one level only |
| Comment | A short text (up to 1000 characters) by a logged-in user under a craft |
| Feed | A user's list of what is new from the people and crafts they follow, newest first |
| Appreciation | A user's single "appreciate" on a craft; the page shows how many people appreciated it |
| Collection | A named list of crafts a user saves, public or private |
| Activity | Events shown to a user on their own profile: their content hidden or shown again, comments, appreciations and follows |
| Public point | The location that may be shown: the exact point, or for region-only crafts the rounded one |
| Ban | An admin's suspension of an account, with a reason; the user can't log in but can write to the moderators |

### 2.4 Stakeholders

People interested in crafts and travellers (interviews P1, P3), people who make or know crafts and want to share them (P2), people who care about the cultural context and about sources (P4), the admins who moderate, and the course instructor.

## 3. Overall description

### 3.1 User classes

| Class | What they can do |
| --- | --- |
| Visitor | Browse the map and the list, search and filter (also by map area), open craft pages with their stories, comments and related crafts, profiles, public collections and the glossary. Asked to log in for anything else |
| User | Everything a visitor can, plus: add crafts and edit or delete their own; write, edit and delete their own story on any craft they can see; comment and delete their own comments; report other users' crafts, stories and comments; suggest a category; follow people and crafts and read their feed; appreciate crafts; keep public and private collections; see their activity and their hidden content with the reason; delete their account |
| Admin | A user with `is_staff`. Everything a user can, plus the Django admin: see what needs attention on its start page, review reports (hide, unhide, delete, dismiss), review category suggestions (approve, rename, merge, reject), merge duplicate materials, techniques and tools, set material groups and descriptions, ban users and read their messages, see hidden content |
| Banned user | Can't log in; after a login with the right password, sees the reason and can write to the moderators (at most three unhandled messages). Their contributions stay |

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

Priority: Must, Should, Could. Change: compared with [Requirements.md](../Documents/Requirements.md). Status: **Completed** (documented, tested and deployed), **Partial**, or **Dropped**. The issue that built each requirement added after milestone 1 is given in brackets. The links to the code, the tests and the deployed pages for each requirement are in [RequirementStatus.md](RequirementStatus.md).

### 4.1 Browsing and search

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-01 | Visitors can browse crafts without an account. | Must | Unchanged | Completed |
| FR-02 | Visitors can search crafts by name (part of the name, any case). Now part of FR-34; name matches rank first. | Must | Modified | Completed |
| FR-03 | Visitors can filter crafts by country, category, material and colour. The material filter also finds materials used in a part, and the kinds of a broader material (FR-49). Crafts with a pending category are found under "Other". | Should | Modified | Completed |
| FR-04 | Crafts are shown as pins on a map; clicking a pin opens a short preview with a link to the craft page. | Must | Unchanged | Completed |
| FR-05 | The map can be filtered with the same filters as the search (FR-03), and shows the same crafts as the list. | Should | Modified | Completed |
| FR-33 | The home page starts with a welcome section: what the site is, how many public crafts it holds from how many countries and contributors, and how to use it. The last step depends on whether the visitor is logged in. Visitors can hide it, and the choice is remembered. | Could | Added | Completed |
| FR-34 | Search finds a craft by its name, description, culture, technique, tools, maker, materials (also those of its parts), part names, details, category, country, region and contributor. It ignores accents and small typos, ranks name matches first, and shows where each result matched. | Must | Added | Completed (#42) |
| FR-35 | The filter lists can be searched by typing. | Should | Added | Completed (#43) |
| FR-46 | Visitors can limit the list and the map to the area currently shown on the map. The search uses only the public coordinates, so a region-only craft can't be located more precisely by narrowing the area (NFR-06). | Should | Added | Completed (#55) |

### 4.2 Craft page

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-06 | Each craft has a page with: name, description, maker, how it was made, materials and tools, culture / community, category, country and location. | Must | Unchanged | Completed |
| FR-07 | A craft page shows at least one photo. Every photo has alt text. | Must | Modified | Completed |
| FR-08 | A craft can have more than one photo (up to 10). A new photo row can be cleared before saving. | Should | Modified | Completed |
| FR-09 | A craft page shows who added it and when, by their full name if they have one, otherwise by username, linked to their profile. | Must | Modified | Completed |
| FR-10 | A contributor can add sources (a link, a description, or both) to a craft. | Should | Unchanged | Completed |
| FR-21 | The maker of a craft can be given by name (optional). The maker does not need an account and can be different from the contributor. | Should | Unchanged | Completed |
| FR-22 | A craft can have optional size notes as text, next to the measurements (FR-36). The year made of milestone 1 is replaced by FR-37. | Could | Modified | Completed |
| FR-25 | A craft can be tagged with colours from a fixed list of 14 (including multicolour). The craft page shows them as named swatches. | Should | Added | Completed |
| FR-26 | A craft can list parts, each with a name and its own materials. Part names are unique per craft (any case). | Should | Added | Completed |
| FR-27 | A craft can have up to 20 attributes (name up to 50 characters, value up to 200, both text, no name twice), shown on the craft page. | Could | Added | Completed |
| FR-36 | A craft can have measurements: length, width, height, depth, diameter and weight, each at most once, with a number, a unit (mm, cm, m, in; g, kg) and "approximate". They are stored in one base unit and shown in a readable unit. The free-text size of FR-22 stays as notes. | Must | Added | Completed (#44) |
| FR-37 | The year made can be exact, around a year, between two years, a century, or unknown (replacing the single year of FR-22). | Should | Added | Completed (#45) |
| FR-38 | Techniques and tools are shared lists like materials: a typed name that exists in any case uses the existing entry, a new one is created, and suggestions appear while typing. Admins can merge duplicate techniques and tools (as FR-32). | Should | Added | Completed (#46) |
| FR-39 | Techniques, tools and materials can have a short description. On the craft page it opens on click or keyboard focus; a glossary page lists every entry with its description and the crafts that use it. | Should | Added | Completed (#46) |
| FR-49 | A material can be a kind of one broader material (one level only), set by admins. Filtering and searching by the broader material also find its kinds; the material lists show kinds under their group. | Should | Added | Completed (#46) |
| FR-20 | A craft page shows related crafts: the same technique, tools, material or country, best matches first. | Should | Modified | Completed (#54) |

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
| FR-30 | Users can delete their account after entering their password. Their crafts stay and show "deleted user"; their stories, comments, reports, follows, appreciations, collections and activity are deleted. | Should | Added | Completed |
| FR-31 | When adding or editing a craft or a part, a user can type materials that aren't in the list yet. A name that already exists in any case uses the existing material. | Should | Added | Completed |
| FR-40 | Every user has a profile page with their name and the crafts and stories they added. Search also finds contributors by name. | Must | Added | Completed (#47) |
| FR-41 | Logged in users see their own crafts and stories in one place, including hidden ones with the reason. | Could | Added | Completed (#47) |

### 4.4 Moderation

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-16 | Logged in users can report a craft as wrong or inappropriate, with a reason (wrong information, inappropriate, copyright, other) and an optional comment. Not their own craft, and only once while their report is open. | Must | Unchanged | Completed |
| FR-17 | Admins can see the reports and hide, unhide, delete or dismiss the reported item (a craft, a story or a comment). One action closes every open report on the same item. The owner of a hidden item sees it with the reason, and is told in their activity when it is hidden or shown again; everyone else gets "not found". | Must | Modified | Completed |
| FR-24 | Admins can approve, rename, merge or reject suggested categories. Only approved categories appear in the category list and filters. Rejecting moves the crafts to an approved category. Approved categories and "Other" can't be merged or rejected. | Should | Modified | Completed |
| FR-29 | Logged in users can report another user's story or comment in the same way as a craft (FR-16), and admins handle these reports and hide or unhide stories and comments in the same way (FR-17). | Should | Added | Completed |
| FR-32 | Admins can merge duplicate materials, techniques and tools: the crafts and parts that used them get the kept entry, and the others are deleted, in one step with a confirmation. The lists show how many crafts (and parts) use each. Merged materials' kinds move to the kept material. | Should | Added | Completed |
| FR-47 | Admins can ban a user with a reason. The user is logged out everywhere; at login they see that the account is suspended, the reason, and a form to contact the moderators, whose messages are listed in the admin. Their contributions stay. | Could | Added | Completed (#57) |
| FR-48 | The admin uses the site's colours, and its start page shows the number of open reports and pending categories, linked to them. | Could | Added | Completed (#56) |

### 4.5 Community

| ID | Requirement | Priority | Change | Status |
| --- | --- | --- | --- | --- |
| FR-18 | Logged in users can comment on crafts they can see. Comments are shown under the craft, and can be reported and hidden like stories (FR-29). | Must | Modified | Completed (#49) |
| FR-19 | Logged in users can appreciate a craft, once per craft, and take it back. The craft page shows the number of appreciations. There are no star ratings. | Should | Modified | Completed (#51) |
| FR-42 | Logged in users can follow other users. Their feed shows the new crafts and stories of the people they follow, newest first. | Must | Added | Completed (#48) |
| FR-43 | Logged in users can follow a craft. New stories, comments and meaningful changes (photos, description, materials or parts) on followed crafts appear in their feed. The craft page shows how many follow it, not who. | Should | Added | Completed (#50) |
| FR-44 | Users see on their profile when their content was hidden or unhidden, commented on or appreciated, and who started following them or their crafts. | Should | Added | Completed (#52) |
| FR-45 | Logged in users can save crafts to named collections, each public or private. | Should | Added | Completed (#53) |

The feed and the activity only show content the user is allowed to see (`visible_to()`), so a craft that gets hidden drops out of its followers' feeds.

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
| UC-02 | Search and filter crafts | Visitor | FR-02, FR-03, FR-05, FR-34, FR-35, FR-46, FR-49 | Colour added as a filter; search across the whole page, typed filter lists, the map area, material groups |
| UC-03 | View craft details | Visitor | FR-06 to FR-10, FR-18 to FR-20, FR-25 to FR-28, FR-36, FR-37, FR-39 | The page also shows colours, parts, attributes, measurements, the date made, explanations, stories, comments, appreciations and related crafts |
| UC-04 | Register | Visitor | FR-11 | Email required and unique |
| UC-05 | Log in / log out | User | FR-11 | Unchanged |
| UC-06 | Add a craft | User | FR-12, FR-14, FR-15, FR-23, FR-25 to FR-27, FR-31 | Optional colours, parts, attributes and new materials in step 3 |
| UC-07 | Edit or delete own craft | User | FR-13 | Unchanged |
| UC-08 | Report a craft, a story or a comment | User | FR-16, FR-29 | Also for stories and comments |
| UC-09 | Review reports | Admin | FR-17, FR-29, FR-48 | Also for stories and comments; unhide added; started from "Needs attention" |
| UC-10 | Review category suggestions | Admin | FR-23, FR-24 | Unchanged |
| UC-11 | Write, edit or delete a story | User | FR-28 | Added |
| UC-12 | Delete account | User | FR-30 | Added |
| UC-13 | Merge duplicate materials, techniques or tools | Admin | FR-32 | Added |
| UC-14 | Follow people and crafts, read the feed | User | FR-42, FR-43 | Added |
| UC-15 | Comment on a craft | User | FR-18 | Added |
| UC-16 | Ban a user | Admin | FR-47 | Added |
| UC-17 | Save crafts to a collection | User | FR-45 | Added |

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

#### UC-16 Ban a user

**Actor:** Admin. **Precondition:** logged in as staff; the user to ban is not staff and not the admin themself.

1. Admin opens Users in the admin, selects the user and chooses "Ban the selected users".
2. System shows a confirmation page asking for the reason, which the user will see.
3. Admin enters the reason and confirms.
4. System marks the account as banned with the reason, who banned it and when, ends all the user's sessions and lists them as "Suspended".
5. The banned user tries to log in with the right password; the system shows "Account suspended" with the reason and a form to write to the moderators.
6. The message appears in the admin under Moderator messages and in "Needs attention"; the admin lifts the ban from there or marks it as handled.

- 1a. A staff account or the admin's own account is selected: it is skipped with a message.
- 5a. Wrong password: the normal login error, so the page doesn't reveal which accounts are banned.
- 5b. Someone else logs in on the same browser: the suspended page closes.
- 5c. Three unhandled messages already: the page says the moderators will read them, and no more can be sent until one is handled.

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
| US-25 | As an admin, I want to merge a misspelled material into the right one, so that the material filter finds every craft. | FR-32 | Should |
| US-26 | As a first-time visitor, I want to be told what the site is and how to use it, so that I know where to start. | FR-33 | Could |
| US-27 | As a visitor, I want to find a craft by any word on its page, such as a material of one of its parts, so that I don't need to know its name. | FR-34 | Must |
| US-28 | As a visitor, I want to see a craft's size in real units, so that I can picture it and compare it with others. | FR-36 | Must |
| US-29 | As a user, I want to say a craft is from "around 1950" or of unknown date, so that I don't have to invent an exact year. | FR-37 | Should |
| US-30 | As a visitor, I want to read what a technique or tool is, so that I understand how a craft was made. | FR-39 | Should |
| US-31 | As a user, I want to follow people and crafts and see what is new in one feed, so that I keep up with what interests me. | FR-42, FR-43 | Must |
| US-32 | As a user, I want to comment on a craft, so that I can ask or add something without writing a whole story. | FR-18 | Must |
| US-33 | As a user, I want to save crafts to my own lists, so that I can find them again, for example to prepare a lesson. | FR-45 | Should |
| US-34 | As a visitor, I want to see only the crafts in the area I'm looking at, so that I can explore one region. | FR-46 | Should |
| US-35 | As an admin, I want to ban a user who keeps posting harmful content, while keeping their other contributions, so that the site stays safe. | FR-47 | Could |
| US-36 | As a visitor, I want filtering by "Wood" to find crafts made of spruce or birch too, so that I don't have to know every kind of wood. | FR-49 | Should |
| US-37 | As a user, I want to see when someone comments on, appreciates or follows my craft, or when an admin hides it and why, so that I know what happens to my contributions. | FR-44 | Should |

## 7. Design

The final data model (every entity and what changed since milestone 1), the architecture with its changes, and the technology decisions TD-01 to TD-11 are in [Design.md](Design.md).

## 8. HTTP status codes

The site uses 200, 302, 400, 403 (including the CSRF page), 404, 405 and 500. When each one is returned and what the visitor sees is in [StatusCodes.md](../Documents/StatusCodes.md); every row there is covered by tests. The status codes of each endpoint are also in the API documentation ([openapi.yaml](openapi.yaml), shown at `/api/docs/`), with three usage scenarios in [API.md](API.md). Commenting, saving to a collection and appreciating also answer in JSON (201, 200, 400, 403) when asked with `Accept: application/json`; to a client that isn't logged in they answer 403 with `{"error": "Log in to do this."}` instead of the redirect to the login page (#58). Swagger UI's "Try it out" runs GET and POST requests; a POST sends the CSRF token in the `X-CSRFToken` header. 401 and 429 are not used: the site redirects to the login page instead of 401, and has no rate limiting (section 13).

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
| Comments and ratings | P1 | FR-18, FR-19, FR-28 |
| Related crafts (same technique elsewhere) | P4 | FR-20 |
| Find a craft by anything on its page | Demo feedback | FR-34, FR-35 |
| Sizes with units, a more precise year made | Demo feedback | FR-36, FR-37 |
| Explanations of techniques, tools and materials | Demo feedback | FR-38, FR-39 |
| Feed, following, comments, rating | Demo feedback | FR-18, FR-19, FR-40, FR-42 to FR-45 |
| Search by location | Demo feedback | FR-46 |
| A themed admin, banning users, "my crafts" | Demo feedback | FR-41, FR-47, FR-48 |
| Sample details must describe the object, not how it was made | Demo feedback | NFR-12, #41 |

### 9.2 Requirements to issues and tests

| Requirement | Issues | Tests |
| --- | --- | --- |
| FR-01, FR-02, FR-03, FR-04, FR-05, FR-25 (filter) | #21, #22, #23 | `craft1/tests.py` |
| FR-06, FR-09, FR-21, FR-22 | #15, #21, #25, #36 | `craft1/tests.py`, `craft1/test_craft_form.py`, `craft1/test_display_names.py` |
| FR-07, FR-08, NFR-07 | #15, #21, #25, #30, #39 | `craft1/test_craft_form.py`, `craft1/test_remove_photo.py`, `filestore/tests.py` |
| FR-10, FR-25, FR-26, FR-27, FR-31 | #17, #18, #21, #26 | `craft1/tests.py`, `craft1/test_craft_form_extras.py` |
| FR-11, FR-30, NFR-02 | #24, #32 | `accounts/tests.py`, `config/test_deploy.py` |
| FR-12, FR-13, FR-14, FR-15, NFR-05, NFR-06 | #15, #21, #22, #25 | `craft1/tests.py`, `craft1/test_craft_form.py` |
| FR-16, FR-17, FR-29 | #19, #28, #40 | `moderation/tests.py`, `moderation/test_report_views.py`, `moderation/test_admin.py` |
| FR-32 | #37 | `craft1/test_material_merge.py`; the admin's site name in `config/test_admin_site.py` |
| FR-33 | #38 | `craft1/test_home_intro.py` |
| FR-34, FR-02 | #42 | `craft1/test_search.py` |
| FR-35 | #43 | `craft1/test_searchable_filters.py` |
| FR-36, FR-22 | #44 | `craft1/test_measurements.py` |
| FR-37 | #45 | `craft1/test_year_made.py` |
| FR-38, FR-39, FR-49, FR-32 (techniques and tools) | #46 | `craft1/test_glossary.py` |
| FR-40, FR-41 | #47 | `craft1/test_profiles.py` |
| FR-42 | #48 | `craft1/test_follow.py` |
| FR-18 | #49 | `craft1/test_comments.py` |
| FR-43 | #50 | `craft1/test_craft_follow.py` |
| FR-19 | #51 | `craft1/test_appreciate.py` |
| FR-44 | #52 | `craft1/test_activity.py` |
| FR-45 | #53 | `craft1/test_collections.py` |
| FR-20 | #54 | `craft1/test_related.py` |
| FR-46 | #55 | `craft1/test_map_area.py` |
| FR-48 | #56 | `craft1/test_admin_theme.py` |
| FR-47 | #57 | `accounts/test_bans.py` |
| FR-23, FR-24 | #26, #29 | `craft1/test_craft_form_extras.py`, `craft1/test_category_review.py` |
| FR-28 | #19, #21, #27 | `craft1/tests.py`, `craft1/test_stories.py` |
| NFR-03, NFR-04 | #21 to #23, #42, #46 to #48, #53, #54 | Query counts in `craft1/tests.py`, `test_search.py`, `test_glossary.py`, `test_profiles.py`, `test_follow.py`, `test_collections.py`, `test_related.py`; clustering checked by hand |
| NFR-06 | #15, #22, #55 | `craft1/tests.py`, `craft1/test_map_area.py` |
| NFR-08 | #20 to #29, #35, #56 | Labels and error summaries in the form tests; the admin's contrast in `craft1/test_admin_theme.py`; axe and keyboard checks by hand |
| NFR-09 | #22, #24, #25, #27, #28, #30, #32 | Owner, staff, CSRF, escaping and file tests in the files above; `config/test_deploy.py` |
| NFR-10 | #35 | `config/tests.py` |
| NFR-11 | #30, #32, #34 | `filestore/tests.py`, `config/test_deploy.py`; the checks on the deployed site and with Docker in [TestPlan.md](TestPlan.md) |
| NFR-12 | #31, #36, #41 | `craft1/test_sample_data.py`; [CREDITS.md](../CREDITS.md) |
| NFR-13 | all | `python manage.py test` |

## 10. Verification

How the requirements were tested, and the results of the automated tests (with the verbose output and the coverage report) are in [TestPlan.md](TestPlan.md). In short: every issue from #15 on added Django tests for its acceptance criteria, run against PostgreSQL; the full suite also passes with `DEBUG=False`; the deployed site and the Docker setup were checked by hand. At the final code submission (6 December) the suite had 616 tests with 96% line and branch coverage. The final run on `main` (11 December, after #58, which was added after the code freeze with the instructor's permission) has 634 tests, all passing, with 93% coverage; the verbose output and the coverage report in `test-results/` are from that run.

## 11. Sample data

`python manage.py load_sample_data` ([README.md](../README.md), section "Sample data") loads 23 crafts from 13 countries on six continents, with 25 photos, descriptions for 21 techniques, 47 tools and 32 materials, 11 sample contributors, 19 stories, 15 comments, 22 follows, 8 followed crafts, 37 appreciations, 5 collections, 4 reports and a category suggestion, so the deployed site has content from the first visit. `build.sh` and the Docker start run it, then `--update` (which applies corrections in `crafts.json` to the crafts already loaded) and `rebuild_search`; running it again adds nothing, and `--remove` deletes only what it added.

- The texts were written for this project. The craft texts are short and factual; the stories are personal, first-person memories of the sample contributors (invented examples, 430 to 720 characters), and the comments include real questions answered by other contributors.
- Every craft, story, comment, follow, appreciation and collection has a date between 24 October and 4 December 2026, so lists, the feed and the activity show a believable history.
- Together the data shows every feature at least once: region-only locations, a maker's name, parts, attributes, measurements, every kind of date made, material groups, colours, several photos, sources, stories, comments, follows, appreciations, public and private collections, open reports on crafts and on spam comments, and a pending category suggestion.
- The sample contributors have usernames starting with `sample-` and a full name. Nobody can log in as them, except `sample-zeynep` (the demo user) and `sample-craftsoutlet` (a spam account for the moderation demo), whose passwords an admin sets in the admin; they are never in the repository.
- After the MVP feedback (#41), details that described how a craft was made rather than the craft itself were corrected, "Sheep wool" became "Wool" and tool names were made consistent. For the final presentation the İznik tile's maker ("a workshop", not a person) was removed and the kilim and the Bizen jar got the dates their photo sources give.
- Every photo is freely licensed (CC0, public domain, CC BY, CC BY-SA) from Wikimedia Commons, has alt text, and shows its author and license as the caption. The full list with sources is in [CREDITS.md](../CREDITS.md) (NFR-12).

## 12. AI use

How an AI assistant was used during the project, for which tasks, how much I relied on it and how its output was checked is in [AI_USAGE.md](AI_USAGE.md).

## 13. Known limitations and future work

| Item | Now | Next step |
| --- | --- | --- |
| Load times (NFR-03) | Query counts are fixed and tested, but load times with about 100 crafts were not measured | Measure the list, the map data and the feed with generated data |
| Search | Searches the craft's own page, not its stories or comments | Add the stories and comments to the search text, weighted below the craft |
| Activity and the feed | Read on the site only; no notifications | Email or browser notifications once an email service exists |
| Password reset and email verification | No email service; a user who forgets their password needs an admin | Configure an email service, then Django's password reset views and a verification link |
| Rate limiting | None; registration, login and reports can be sent as often as wanted | Limit login attempts and reports per user and per IP |
| Mobile (NFR-01) | Desktop only | A layout for the craft form and the map on small screens, then testing on phones |
| Hosting | The free database expires on 30 December 2026, no backups, the app sleeps | Recreate the database before it expires; later a paid database or one that doesn't expire, with backups |
| Photo storage | In the database (TD-08), which fills a small free database quickly | Object storage as a third `MEDIA_STORAGE` value |
| Reporters | Not notified when their report is handled | An event in the reporter's activity (FR-44), or an email once email is set up |
| Banned users' content | Stays visible after a ban | An admin action that hides all of a banned user's content at once |
| Sample crafts in the admin | Changes to sample crafts in the admin are reset from `crafts.json` on the next deploy | Edit `crafts.json` instead, or stop running `--update` once the data is final |
| Categories that don't fit, category-specific details | One category per craft; "Other" for the rest | On hold: suggested detail names per category, defined by admins |
| Help text for details | Details can describe the process instead of the object | Postponed: a clearer help text in the craft form |
| Attributes on parts, tags, searching near the user or by place name | Not planned | Left out after the demo feedback: the form would need nested formsets; tags would duplicate materials and categories; place names need an outside geocoding service |
