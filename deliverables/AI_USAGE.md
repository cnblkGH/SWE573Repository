# AI usage

Indigenous Crafts Showcase, final code submission (`main`, 6 December 2026). Covers the whole project, from the milestone 1 documents to the final code submission.

**Tool:** Claude (Anthropic), in the Claude app. From #20 on, the assistant could read the project folder on my computer, so it could see the code and documents it was talking about. The only other AI tool was Docker Desktop's assistant, tried once on 6 December while looking into a port conflict; it added a retry loop to `docker/entrypoint.sh`, which I reverted, so nothing from it is in the repository.

**Where the details are:** for #15 to #32, #35 and every issue from #37 to #57 there is an entry in the [AI development log](../Documents/AI_Development_Log.md) (entries 1 to 39), with what I asked, what I used, changed or rejected, and how I checked it. The assistant's replies are saved unchanged in [Documents/ai-log/](../Documents/ai-log/). For milestone 1, for #34 to #36 and for the work after #57 (the fixes after the full test run, the visual touch-ups, the final sample data and these documents) I didn't keep a per-issue log; they're described below.

## How my use of it changed over the project

### Milestone 1: drafting documents (#5 to #14, #16)

I did the analysis of the existing sites and the four interviews myself, and wrote rough notes ([elicitation_notes.md](../Documents/elicitation_notes.md) is still in that form). I used Claude to turn my notes and decisions into the requirements, the use cases and user stories, the data model, the architecture with TD-01 to TD-08, and the milestone 1 summary. I also used it to talk through choices before I made them, for example Django against Flask, PostgreSQL in development too, and how to keep the photos when the free host wipes its disk (TD-08).

**Reliance:** moderate. The structure and wording of these documents leaned on the assistant; the content (who the users are, what a craft page needs, what the interviewees asked for, every decision) came from me. I went through each draft and changed it until it said what I had decided. Several decisions came out of my own rereading, like making a craft one specific item rather than a whole tradition, and letting users suggest categories.

### First models: asking for code (#15 to #19)

For the models I described the fields from DataModel.md and asked for `models.py` and `admin.py`, then for each addition (parts and attributes, colours, stories and reports). I saved every reply unchanged and wrote down what I used as it was, what I changed and what I rejected (log entries 1 to 4).

**Reliance:** moderate. The code was a starting point. I changed a lot of it: names unique in any case instead of lowercased materials, staff being able to see hidden crafts, database constraints next to the validators, indexes, cleaning up photo files, `alt_text` on photos. I rejected its reason for adding alt text, because it quoted a user story (US-06) that is about something else. By #19 I put the hard rules (exactly one report target, one open report per user) into the request myself, and compared its version with what I had planned.

### Features: explanation first, then building (#20 to #31, #35)

From the frontend base on, I worked differently. For each issue I first wrote the issue with its tasks and acceptance criteria, then asked the assistant to explain what the issue needs: how Django handles it, what the risks are, how to test it. Then I built it step by step, going back for snippets, checks and longer drafts of the repetitive parts (templates, formsets, tests). Each log entry from 5 on has the key points of those explanations, what was implemented, and the checks. The explanations are saved in `ai-log/`.

**Reliance:** high. Much of the code in these issues started as the assistant's snippets and drafts. What stayed mine: the issues and acceptance criteria, deciding what to accept, running the tests, and checking every acceptance criterion by hand in the browser. Branches, commits and merges were always done by me.

This is where my checks mattered most:

- **#21:** all tests passed, but my manual check found that a story hidden by an admin was still shown on the craft page. None of the tests had created a hidden story. Fixed, and a test added.
- **#24:** I switched the password rules off for the development phase. They had to be turned back on before going live, which became part of #32.
- **#25:** when I tried the craft form with empty fields, none of my error messages appeared. The browser's own `required` check stopped the form before the server saw it. We added `novalidate`, so the server's error summary handles everything.
- **#25, #27, #28:** some test failures were mistakes in the tests themselves: a test category that clashed with a starter category ("Basketry"), and text checks that broke on HTML-escaped apostrophes. I fixed the tests, not the code.
- **#28:** every report admin page crashed with a `FieldError`, because the suggested ordering used an annotation name too early. The tests found it before I merged.
- **#30:** after testing the database storage, photos suddenly gave 404 locally. It wasn't a bug: I had left `MEDIA_STORAGE=database` set in my terminal.
- **#31:** loading the sample data failed with "no more than 6 decimal places": JSON numbers became floats. The tests found it. The craft texts were drafted with the assistant and checked by me. Choosing the photos was my job, and it took the longest. I dropped three crafts (a Hmong cloth, a Harari basket, a Maasai collar) because I couldn't find a photo with a licence I could verify, rewrote the alt texts after looking at each photo, and moved some locations to where the craft really comes from.
- **#35:** the automated tests for the error pages passed, but I didn't do the manual checks in this issue. They moved to #32 and were done on the deployed site.

### Deployment (#32)

The assistant compared the free hosts with their current terms (Render, Render with Neon, Railway, Koyeb, PythonAnywhere). I chose Render alone, accepting that the free database expires after 30 days. It drafted `render.yaml`, `build.sh` and the deployment settings. I created the services on Render, typed the secret key into the dashboard myself (the assistant never saw it), created the staff account from my laptop and did the live checks. The first test run failed with `No module named 'whitenoise'`; that was my `pip` installing outside the virtual environment, not the code.

**Reliance:** high for the files, none for the hosting choice and the account and secret handling.

### MVP deliverables (#34)

For #34 I didn't keep a per-issue AI log. The deliverables (SRS, design, requirement status, API documentation, test plan, installation guide, the Docker setup, this document and the individual contributions) were drafted with the assistant from the code, the issues, the log and the deployed site. I decided what counts as completed, partial, not started or dropped (dropping NFR-01, mobile, was my decision). I checked the documents against the code and the live site and ran the tests and the Docker setup.

**Reliance:** high for the text. The checking and the decisions were mine.

### Demo preparation and the milestone review (#36 to #40)

Before the demo I made five more changes: contributors shown by name with ten more sample crafts (#36), merging materials and the site name in the admin (#37), the welcome section (#38), "Remove photo" (#39) and the report list link (#40). For each, the assistant explained the change and drafted the code, the tests and a change log entry; I ran the tests, tried every change in the browser and on the deployed site, and made the branches, commits and merges. After the demo, it helped me sort the class's feedback into a plan (#41 to #57) and update the SRS, the other deliverables and the milestone review. Which feedback to take, drop or put on hold was my decision. #37 to #40 have log entries 19 to 22.

### Final milestone (#41 to #57)

The issues planned after the MVP presentation are logged one entry each (entries 23 to 39). I worked the same way as for #20 to #31: the issue and its acceptance criteria first, then an explanation of what it needs, then building it with the assistant's code and drafts, the tests and the checks by me. With seventeen issues to build before the code submission on 6 December, the assistant wrote most of the code of each issue in one go, and my part was the order of the issues, the acceptance criteria, trying each issue in the browser, and sending back what didn't work.

**Reliance:** high for the code and the text. What my checks found in this period:

- **#46:** one query-count test failed (8 queries instead of 7) because the test craft had no tools; the test data was fixed, not the code.
- **#47:** the last letter of the header search text was cut off, and the full list of material kinds made the craft form too long; both changed after I looked at the pages.
- **#52:** I asked for a "new / old" mark in the feed, then saw that reading one item could mark others as old; I had the change reverted and kept the feed as it was.
- **#55:** I didn't like the "Search this area" button on top of the map; it moved to the toolbar above it.
- **#57:** after a banned login I logged in as admin in the same browser and could still send a message as the banned user. Fixed, with a test. I also asked for the ban to be lifted from the messages, for the messages to show in "Needs attention", and for sortable columns and filters.
- **Full test run:** the first run of all 616 tests had 4 failures and 2 errors in older tests that the new issues had changed around; the tests were corrected.

### Final sample data and documents (6 December)

For the final presentation I asked the assistant to review the sample data. It found a maker that wasn't a person (the İznik tile) and two crafts without the dates their photo sources give, and added dates, longer personal stories, comments (including two spam comments for the moderation demo), follows, appreciations, collections and two accounts that can log in. I decided the password must not be in the repository, so the accounts are loaded without one and I set their passwords in the admin. The assistant then updated the deliverables from the code, the change log and the test results; I set the dates of the milestones, checked the documents against the site and ran the tests, Docker and the deployment.

**Reliance:** high for the data and the text. The scenario, the data decisions and the checks were mine.

## Reliance at a glance

| Work | Issues | Reliance | How I checked it |
| --- | --- | --- | --- |
| Milestone 1 documents | #5, #7, #9 to #12, #16 | Moderate | Reread and changed against my notes and decisions |
| Project setup, PostgreSQL, settings | #8, #14 | Moderate | Ran the site, `check`, `migrate` |
| Models | #15, #17, #18, #19 | Moderate | Changed and rejected parts of the code (log entries 1 to 4), tests, admin checks |
| Pages, forms, moderation, storage, sample data, error pages | #20 to #31, #35 | High | Tests for every acceptance criterion, manual and axe checks, bugs fixed before merging (log entries 5 to 17) |
| Deployment | #32 | High (files) | Live checks on the deployed site, `check --deploy` (log entry 18) |
| Final deliverables, Docker, API docs | #34 | High (text) | Checked against the code and the site; tests, Docker run |
| Demo preparation, plan for the final milestone, milestone review | #36 to #40 | High | Tests, checks in the browser and on the deployed site (log entries 19 to 22); the feedback decisions were mine |
| Final milestone issues | #41 to #57 | High | Tests for every acceptance criterion and checks by hand (log entries 23 to 39); the full run of 616 tests |
| Final sample data and documents | – | High | Loaded locally and on the deployed site; documents checked against the code and the site |
| Scope and hosting decisions, photo choice, commits and merges | all | None | – |

## What I took from it

- **Passing tests don't prove an acceptance criterion.** The hidden-story bug got through tests that looked complete. Since then I checked each criterion by hand as well, and added a test whenever a manual check found something.
- **Ask for the explanation before the code.** In #15 I got finished files and spent my time changing them. From #20, asking first what the issue needs, and why, meant I understood the code before it existed, and could tell when a snippet didn't fit.
- **The assistant is confident when it's wrong.** It gave a wrong reason for alt text, an ordering that crashed, and a float that broke a decimal field. Each looked fine until it was run or checked.
- **Some answers can't come from it.** Whether a photo's licence is real, which host I could live with and what the interviewees meant all had to come from me.

All of the repository and its documents are my responsibility. Everything the assistant produced was read, run and checked by me before I committed it.
