# Use Cases & User Stories

## Actors

- Visitor - not logged in
- User - registered and logged in
- Admin

## User Stories

**Visitor**

- As a visitor, I want to look at crafts without making an account so that I can just browse quickly. (FR-01)
- As a visitor I want to search crafts by name. (FR-02)
- As a visitor, I want to see crafts on a map so I can find crafts from where im travelling. (FR-04)
- As a visitor I want to filter by country/category/material (FR-03)
- As a visitor I want to see the craft page with how its made, materials, culture etc (FR-06)

**User**

- As a user, I want to register and log in so I can add crafts. (FR-11)
- As a user I want to add a craft with photos and location so that others can learn about it. (FR-12, FR-07)
- As a user I want to edit or delete my crafts (FR-13)
- As a user I want to only show the region of a craft and not the exact place, so my home isnt on the map (FR-15)
- As a user I want to report a craft if the info is wrong (FR-16)

**Admin**

- As an admin I want to see reports and remove crafts (FR-17)

## Use Cases

### UC-01 Browse crafts on the map

**Actor:** Visitor

**Precondition:** none

**Steps:**

1. Visitor opens the home page
2. System shows the map with pins for crafts
3. Visitor clicks a pin
4. System shows a short preview
5. Visitor clicks the link and goes to the craft page

### UC-02 Add a craft

**Actor:** User

**Precondition:** user is logged in

**Steps:**

1. User clicks "Add craft"
2. System shows the form
3. User fills name, description, how its made, materials, culture
4. User uploads a photo
5. User picks location on map (exact or region only)
6. User submits
7. System saves it and shows the craft page

### UC-03 Report a craft

**Actor:** User

**Steps:**

1. User opens a craft page
2. clicks report
3. writes reason
4. submits

### UC-04 Review reports

Actor: Admin

Precondition: admin logged in, there are reports

Steps:

1. Admin goes to the reports page (django admin?)
2. sees list of reports with the craft and reason
3. opens the craft
4. hides or deletes it, or ignores the report

### UC-05 Search

Actor: Visitor (or user)

Steps:

1. types a name in the search box
2. system shows matching crafts in a list (and on map?)
3. visitor picks one, goes to craft page

### UC-06 Register / login

Actor: Visitor

Steps:

1. clicks register
2. enters username, email, password
3. system creates account and logs them in

Login is the same but just username + password
