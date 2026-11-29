# HTTP status codes

Which status codes the site returns and when. For the final SRS (#34). Every row is covered by tests (the issue in brackets).

| Code | When | What the visitor sees |
| --- | --- | --- |
| 200 OK | A page or the map data loads; a form is shown again with its errors after an invalid POST | The page; for a form, the error summary at the top and the errors under the fields (#24–#28) |
| 302 Found | After a successful POST (saving, deleting, logging in or out, reporting); a page that needs login opened by a visitor (to the login page with `next`); a logged-in user opening login or register (to the home page) | The next page, usually with a short message |
| 400 Bad Request | The request itself is broken, e.g. a disallowed host header or a malformed request (`SuspiciousOperation`) | The 400 page (#35) |
| 403 Forbidden | Editing or deleting someone else's craft (#25), reporting your own craft or story (#28), a staff user without the needed permission in the admin (non-staff users are sent to the admin login instead) | The 403 page (#35) |
| 403 Forbidden (CSRF) | A form sent without a valid CSRF token, e.g. after the session expired or after logging out in another tab | The "This form has expired" page (#35) |
| 404 Not Found | An unknown URL; a craft or story that doesn't exist or is hidden from this user (#21, #25, #27, #28); deleting a story you don't have; a stored photo that doesn't exist or isn't an image (#30) | The 404 page (#35) |
| 405 Method Not Allowed | A GET to log out (#24); any method other than GET / POST on the form pages, or other than GET / HEAD on stored photos (#30) | An empty page; only reachable by typing a URL or with tools |
| 500 Internal Server Error | An unexpected error in the code | The 500 page, without any details; the error and its traceback are written to the log (#35) |

Not used: 401 (the site uses sessions and redirects to the login page instead), 429 (no rate limiting, see the future work in the final SRS).

With `DEBUG=True` (development only) Django shows its detailed debug pages for 404 and 500 instead.
