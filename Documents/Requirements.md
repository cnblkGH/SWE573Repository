# Requirements

## Functional Requirements

### Browsing and search

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-01 | Visitors can browse crafts without an account. | Must |
| FR-02 | Visitors can search crafts by name. | Must |
| FR-03 | Visitors can filter crafts by country, category and material. | Should |
| FR-04 | Crafts are shown as pins on a map, clicking a pin opens a short preview with a link to the craft page. | Must |
| FR-05 | The map can be filtered with the same filters as the search (FR-03). | Should |

### Craft page

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-06 | Each craft (one specific handmade item) has a page with: name, description, maker, how it was made, materials and tools, culture / community, category, country and location. | Must |
| FR-07 | A craft page shows at least one photo. | Must |
| FR-08 | A craft can have more than one photo. | Should |
| FR-09 | A craft page shows who added it and when. | Must |
| FR-10 | A contributor can add sources (links or references) to a craft. | Should |
| FR-21 | The maker of a craft can be given by name (optional). The maker does not need an account and can be different from the contributor. | Should |
| FR-22 | A craft can have optional item details: size / dimensions and approximate year made. | Could |

### Accounts and contributing

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-11 | Users can register and log in. | Must |
| FR-12 | Logged in users can add a new craft. | Must |
| FR-13 | Users can edit or delete only the crafts they added. | Must |
| FR-14 | When adding a craft, the user picks the location on a map. | Must |
| FR-15 | The user can choose to show only the region / city instead of the exact location. | Should |
| FR-23 | When adding or editing a craft, a user can suggest a new category if none of the existing ones fits. | Should |

### Moderation

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-16 | Logged in users can report a craft as wrong or inappropriate, with a reason. | Must |
| FR-17 | Admins can see the reports and hide or remove the reported craft. | Must |
| FR-24 | Admins can approve, rename, merge or reject suggested categories. Only approved categories appear in the category list and filters. | Should |

### Later

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-18 | Users can comment on crafts. | Could |
| FR-19 | Users can rate crafts. | Could |
| FR-20 | A craft page shows related crafts (same technique or category in other places). | Could |

## Non-Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| NFR-01 | Works on desktop and mobile browsers. | Must |
| NFR-02 | Passwords are not stored as plain text. | Must |
| NFR-03 | Search results and the map load in under 2 seconds with around 100 crafts. | Should |
| NFR-04 | The map stays readable when there are many pins (grouping / clustering). | Should |
| NFR-05 | Required fields are validated before a craft is saved. | Must |
| NFR-06 | An exact location is never shown if the contributor chose region only (FR-15). | Must |
| NFR-07 | Uploaded photos are limited in size and file type (jpg, png). | Should |

## 
