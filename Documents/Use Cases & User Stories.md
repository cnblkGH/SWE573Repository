# Use Cases & User Stories (0.2)

## Actors

| Actor | Description |
| --- | --- |
| Visitor | Anyone using the site without logging in. Can browse, search and view crafts. |
| User | A registered, logged-in visitor. Can do everything a visitor can, plus add, edit and report crafts. |
| Admin | Site moderator. Reviews reports and can hide or remove any craft. Uses the Django admin for now. |

A user is also a visitor, so the visitor use cases apply to users too.

## User Stories

### Visitor

**US-01** As a visitor, I want to browse crafts without creating an account, so that I can look around quickly. (FR-01, Must)

- The home page, map and craft pages open without login
- Pages that need login (add, edit, report) redirect to the login page

**US-02** As a visitor, I want to see crafts as pins on a world map, so that I can find crafts from a place I'm visiting. (FR-04, Must)

- Every visible craft with a location has a pin
- Clicking a pin shows the name, a small photo and a link to the craft page

**US-03** As a visitor, I want to search crafts by name, so that I can find a craft I already heard about. (FR-02, Must)

- Search is not case sensitive and matches part of the name ("kilim" finds "Anatolian Kilim")
- If nothing matches, the page says so

**US-04** As a visitor, I want to filter crafts by country, category and material, so that I only see what I'm interested in. (FR-03, FR-05, Should)

**US-05** As a visitor, I want to open a craft page with how it's made, the materials and tools, and the culture it comes from, so that I learn more than just what it looks like. (FR-06, FR-07, FR-08, Must)

- The page shows name, description, how it is made, materials and tools, culture / community, location and at least one photo
- If there are more photos they are shown too

**US-06** As a visitor, I want to see who added a craft and its sources, so that I can judge if the information is reliable. (FR-09, FR-10, Must for FR-09)

- The page shows the contributor's username and the date it was added
- Sources are shown as a list of links, if there are any

### User

**US-07** As a visitor, I want to register and log in, so that I can contribute crafts. (FR-11, Must)

- Register with username, email and password
- Password rules are Django's default validators
- After registering the user is logged in

**US-08** As a user, I want to add a craft with photos and a location, so that others can learn about it. (FR-12, FR-14, Must)

- The form has all the fields from US-05, a photo upload and a map to pick the location
- Required fields: name, description, location, one photo
- After saving, the user is taken to the new craft page

**US-09** As a user, I want to show only the region of a craft instead of the exact spot, so that my workshop or home address is not public. (FR-15, NFR-06, Should)

**US-10** As a user, I want to edit or delete the crafts I added, so that I can fix mistakes. (FR-13, Must)

- Edit and delete buttons only appear on the user's own crafts
- Trying to edit someone else's craft by URL gives an error (403)
- Delete asks for confirmation

**US-11** As a user, I want to report a craft that is wrong or inappropriate, so that admins can check it. (FR-16, Must)

- Report has a reason (dropdown: wrong information, inappropriate, copyright, other) and an optional comment
- A user can't report the same craft twice

### Admin

**US-12** As an admin, I want to see all open reports and hide or remove the reported craft, so that the content stays trustworthy. (FR-17, Must)

- Reports list shows the craft, reason, reporter and date
- Admin can hide the craft (not visible to visitors), delete it, or dismiss the report

### Later (not for this milestone)

- US-13 As a user, I want to comment on crafts. (FR-18)
- US-14 As a user, I want to rate crafts. (FR-19)
- US-15 As a visitor, I want to see related crafts on a craft page. (FR-20)

## Use Cases

| ID | Name | Actor | Requirements |
| --- | --- | --- | --- |
| UC-01 | Browse crafts on the map | Visitor | FR-01, FR-04 |
| UC-02 | Search and filter crafts | Visitor | FR-02, FR-03, FR-05 |
| UC-03 | View craft details | Visitor | FR-06 to FR-10 |
| UC-04 | Register | Visitor | FR-11 |
| UC-05 | Log in / log out | User | FR-11 |
| UC-06 | Add a craft | User | FR-12, FR-14, FR-15 |
| UC-07 | Edit or delete own craft | User | FR-13 |
| UC-08 | Report a craft | User | FR-16 |
| UC-09 | Review reports | Admin | FR-17 |

### UC-01 Browse crafts on the map

**Actor:** Visitor

**Precondition:** none

**Main flow:**

1. Visitor opens the home page.
2. System shows the world map with a pin for each visible craft.
3. Visitor zooms / moves the map.
4. Visitor clicks a pin.
5. System shows a popup with the craft name, a photo and a "View craft" link.
6. Visitor clicks the link (continues in UC-03).

**Alternative flows:**

- 2a. There are no crafts yet: the map is shown empty.
- 2b. Many pins close together are grouped into a cluster with a number; clicking it zooms in. (NFR-04)

**Postcondition:** none (nothing is changed)

### UC-02 Search and filter crafts

**Actor:** Visitor

**Precondition:** none

**Main flow:**

1. Visitor types a name in the search box and submits.
2. System shows a list of matching crafts (name, photo, country).
3. Visitor optionally picks a country, category and/or material filter.
4. System updates the list and the map to show only matching crafts.
5. Visitor clicks a craft (continues in UC-03).

**Alternative flows:**

- 2a. No craft matches: system shows "No crafts found" and keeps the search text.
- 1a. Visitor uses only the filters without a search text: system shows all crafts matching the filters.

Note: filters are Should, so step 3-4 may come after Milestone 1.

### UC-03 View craft details

**Actor:** Visitor

**Precondition:** the craft exists and is not hidden

**Main flow:**

1. Visitor opens a craft page (from the map, search or a link).
2. System shows the name, photos, description, how it is made, materials and tools, culture / community, location on a small map, sources, the contributor and date added.
3. If the visitor is the owner, the page also shows Edit and Delete. If logged in, it shows Report.

**Alternative flows:**

- 1a. The craft doesn't exist or is hidden: system shows a 404 page.
- 2a. The contributor chose region only: the small map shows the region, not the exact point.

### UC-04 Register

**Actor:** Visitor

**Precondition:** visitor is not logged in

**Main flow:**

1. Visitor clicks "Register".
2. System shows the form (username, email, password, password again).
3. Visitor fills it and submits.
4. System creates the account and logs the visitor in.
5. System redirects to the home page.

**Alternative flows:**

- 3a. Username or email already used: error message, form stays filled except passwords.
- 3b. Password too weak or passwords don't match: error message.

**Postcondition:** a new user account exists.

### UC-05 Log in / log out

**Actor:** User

**Main flow:**

1. User clicks "Log in".
2. User enters username and password.
3. System logs the user in and returns to the page they came from.
4. Later, the user clicks "Log out" and the system logs them out.

**Alternative flows:**

- 2a. Wrong username or password: "Invalid username or password", no hint which one is wrong.

### UC-06 Add a craft

**Actor:** User

**Precondition:** user is logged in

**Main flow:**

1. User clicks "Add craft".
2. System shows the craft form.
3. User enters name, description, how it is made, materials and tools, culture / community, category and country.
4. User uploads one or more photos.
5. User clicks the location on the map, and chooses "exact" or "region only".
6. User optionally adds sources (links).
7. User submits.
8. System validates and saves the craft with the user as owner and the current date.
9. System shows the new craft page.

**Alternative flows:**

- 1a. User is not logged in: system redirects to log in, then back to the form.
- 8a. A required field is missing or a photo is the wrong type / too big: system shows the errors and keeps what was entered. (NFR-05, NFR-07)

**Postcondition:** the craft is saved and appears on the map and in search.

### UC-07 Edit or delete own craft

**Actor:** User (owner of the craft)

**Precondition:** user is logged in and is the owner

**Main flow (edit):**

1. User opens their craft page and clicks "Edit".
2. System shows the craft form filled with the current data.
3. User changes fields and submits.
4. System validates, saves and shows the updated page.

**Main flow (delete):**

1. User clicks "Delete" on their craft page.
2. System asks "Are you sure?".
3. User confirms.
4. System deletes the craft and its photos and goes back to the home page.

**Alternative flows:**

- 1a. User is not the owner (e.g. typed the edit URL): system returns 403.
- 3a (delete). User cancels: nothing changes.

### UC-08 Report a craft

**Actor:** User

**Precondition:** user is logged in and is not the owner of the craft

**Main flow:**

1. User clicks "Report" on a craft page.
2. System shows a small form with a reason and a comment box.
3. User picks a reason, optionally writes a comment and submits.
4. System saves the report as "open" and shows "Thanks, an admin will check this".

**Alternative flows:**

- 3a. User already reported this craft: system shows "You already reported this craft".

**Postcondition:** an open report exists for the craft.

### UC-09 Review reports

**Actor:** Admin

**Precondition:** admin is logged in to the Django admin

**Main flow:**

1. Admin opens the Reports list.
2. System shows open reports with craft, reason, comment, reporter and date.
3. Admin opens a report and looks at the craft.
4. Admin chooses one: hide the craft, delete the craft, or dismiss the report.
5. System applies the action and marks the report as closed.

**Alternative flows:**

- 4a. Several reports for the same craft: closing one closes all of them? (not decided)

**Postcondition:** report is closed; the craft is hidden / deleted / unchanged.

## 
