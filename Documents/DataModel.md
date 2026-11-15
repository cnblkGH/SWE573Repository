# Data Model

Based on Documents/Requirements.md (FR-01 to FR-24) and the decisions in the use cases doc.



## Entities

| Entity | What it is |
| --- | --- |
| User | Django's built-in `auth.User`. Admins are users with `is_staff = True`. |
| Craft | One specific handmade item. The main entity. |
| Category | Type of craft (textiles, ceramics, ...). Starter list from the admin, users can suggest new ones. |
| Material | What a craft is made of (wool, clay, silver...). Shared between crafts so it can be filtered. |
| Photo | An image of a craft. A craft has one or more. |
| Source | A link or reference about a craft. |
| Report | A user's report about a wrong or inappropriate craft. |

## Fields

Required = must be filled when the user submits the form. Types are Django field types.

### Craft

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| id | AutoField (PK) | auto | |
| name | CharField(200) | yes | |
| description | TextField | yes | short summary |
| maker_name | CharField(150) | no | the person who made it, can be different from author (FR-21) |
| how_made | TextField | yes | technique, steps |
| technique | CharField(100) | no | main technique, e.g. "weaving", "embroidery". Could be used for related crafts (FR-20) later |
| tools | CharField(200) | no | short free text, comma separated, e.g. "hand loom, wooden comb" |
| materials | ManyToManyField(Material) | yes, at least 1 | |
| culture | TextField | yes | culture / community / background |
| category | ForeignKey(Category, PROTECT) | yes | can be a pending category (FR-23) |
| country | CountryField (django-countries) | yes | stores the 2-letter ISO code, dropdown comes with the package |
| latitude | DecimalField(9, 6) | yes | always the exact point the user clicked |
| longitude | DecimalField(9, 6) | yes | |
| location_precision | CharField(10) | yes | "exact" or "region", default "exact" (FR-15) |
| region_name | CharField(150) | no | e.g. "Oaxaca, Mexico". Shown when precision is region |
| size | CharField(100) | no | free text, e.g. "30 x 40 cm" (FR-22) |
| year_made | PositiveIntegerField | no | approximate (FR-22) |
| author | ForeignKey(User, SET_NULL, null) | auto | the logged in user who added it (FR-09). Empty if the account was deleted, the craft stays |
| created_at | DateTimeField(auto_now_add) | auto | |
| updated_at | DateTimeField(auto_now) | auto | |
| is_hidden | BooleanField | auto | default False, set by admin (FR-17) |
| hidden_reason | TextField | no | shown to the owner only |

### Category

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| id | AutoField (PK) | auto | |
| name | CharField(50, unique) | yes | |
| status | CharField(10) | auto | "pending", "approved", "rejected". Starter list is approved |
| suggested_by | ForeignKey(User, SET_NULL, null) | no | empty for the starter list |
| created_at | DateTimeField(auto_now_add) | auto | |

### Material

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| id | AutoField (PK) | auto | |
| name | CharField(50, unique) | yes | saved in lowercase so "Wool" and "wool" are the same |

### Photo

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| id | AutoField (PK) | auto | |
| craft | ForeignKey(Craft, CASCADE) | yes | |
| image | ImageField(upload_to="crafts/") | yes | jpg / png, max 5 MB (NFR-07). Needs Pillow |
| caption | CharField(200) | no | |
| order | PositiveIntegerField | auto | first one is the main photo |
| uploaded_at | DateTimeField(auto_now_add) | auto | |

### Source

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| id | AutoField (PK) | auto | |
| craft | ForeignKey(Craft, CASCADE) | yes | |
| url | URLField | no | |
| description | CharField(300) | no | e.g. a book reference. url or description must be filled |

### Report

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| id | AutoField (PK) | auto | |
| craft | ForeignKey(Craft, CASCADE) | yes | |
| reporter | ForeignKey(User, CASCADE) | auto | |
| reason | CharField(20) | yes | "wrong_info", "inappropriate", "copyright", "other" |
| comment | TextField | no | |
| status | CharField(10) | auto | "open", "resolved", "dismissed" |
| created_at | DateTimeField(auto_now_add) | auto | |
| resolved_at | DateTimeField(null) | no | set when the admin closes it |

Constraint: one open report per (craft, reporter), so the same user can't report a craft twice while it's open.

## Relationships

- User 0..1 - * Craft (author). A user can add many crafts, a craft has one author (or none if the account was deleted).
- User 1 - * Report (reporter)
- User 0..1 - * Category (suggested_by)
- Category 1 - * Craft. A craft has exactly one category.
- Craft * - * Material. Through Django's automatic join table.
- Craft 1 - 1..* Photo
- Craft 1 - * Source
- Craft 1 - * Report

## Rules that are not just fields

- **Region-only location (NFR-06):** the exact lat/lng is always stored, but when `location_precision = "region"`, views and the map data only get the coordinates rounded to 1 decimal (about 10 km) plus `region_name`. The exact values never go to the template / JSON. This has to be done in one place (a model method like `public_location()`), not in every view.
- **Hidden crafts:** visitors get 404. The owner still sees it with "hidden by admin: <hidden_reason>".
- **Closing reports (UC-09):** when the admin hides / deletes / dismisses, every open report for that craft gets the same status and `resolved_at`.
- **Category merge (UC-10):** move the crafts to the other category, then delete the suggested one. Rejecting works the same way but marks it "rejected" instead of deleting.
- **Pending categories:** crafts with a pending category show it as "Other" in the filters until approved.

## Requirements mapping

| Requirement | Where in the model |
| --- | --- |
| FR-01, FR-02, FR-04, FR-05 | Not model things (views / map). Search uses `Craft.name`, the map uses `latitude` / `longitude` |
| FR-03 | `Craft.country`, `Craft.category`, `Craft.materials` |
| FR-06 | Craft: name, description, maker_name, how_made, technique, tools, materials, culture, category, country, location fields |
| FR-07, FR-08 | Photo (1..* per craft) |
| FR-09 | `Craft.author`, `Craft.created_at` |
| FR-10 | Source |
| FR-11 | Django User |
| FR-12, FR-13 | `Craft.author` (owner check) |
| FR-14 | `Craft.latitude`, `Craft.longitude` |
| FR-15 | `Craft.location_precision`, `Craft.region_name` |
| FR-16 | Report |
| FR-17 | `Craft.is_hidden`, `Craft.hidden_reason`, `Report.status` |
| FR-18, FR-19, FR-20 | Not in v1 (Could). Comments and ratings would be new tables, related crafts could use `technique`, `category` and `country` |
| FR-21 | `Craft.maker_name` |
| FR-22 | `Craft.size`, `Craft.year_made` |
| FR-23 | `Category.status`, `Category.suggested_by` |
| FR-24 | `Category.status` |
| NFR-02 | Django User (hashed passwords) |
| NFR-05, NFR-07 | Form validation + required fields above |
| NFR-06 | `public_location()` rule above |

## Decided

- Country uses the django-countries package (`CountryField`). Add `django-countries` to requirements.txt.
- Crafts are kept when their author deletes their account (`author` is SET_NULL). The craft page shows "deleted user" as the contributor. The craft can then only be edited by an admin.
- Photo files are kept on the disk in development and in the database when deployed (Architecture.md, TD-08). The `StoredFile` table for that is part of the storage, not the craft model, so it isn't in the ER diagram. Photos are resized to max 1600 px on upload.
- Reports are deleted when the reporter deletes their account (`reporter` is CASCADE).
- Tools stay a short optional free-text field. Revisit only if a filter or related-crafts feature needs them. `technique` is a separate field since that's what links similar crafts.


