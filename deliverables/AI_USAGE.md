# AI usage

Indigenous Crafts Showcase, milestone review (`main` after #40). Covers the whole project, from the milestone 1 documents to the milestone review on 5 December 2026.

**Tool:** Claude (Anthropic), in the Claude app. No other AI assistant was used. From #20 on, the assistant could read the project folder on my computer, so it could see the code and documents it was talking about.

**Where the details are:** for #15 to #32, #35 and every issue from #37 on there is an entry in the [AI development log](../Documents/AI_Development_Log.md), with what I asked, what I used, changed or rejected, and how I checked it. The assistant's replies are saved unchanged in [Documents/ai-log/](../Documents/ai-log/). For milestone 1 and for #34 to #36 I didn't keep a per-issue log; they're described below.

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

### Final deliverables (#34)

For #34 I didn't keep a per-issue AI log. The deliverables (SRS, design, requirement status, API documentation, test plan, installation guide, the Docker setup, this document and the individual contributions) were drafted with the assistant from the code, the issues, the log and the deployed site. I decided what counts as completed, partial, not started or dropped (dropping NFR-01, mobile, was my decision). I checked the documents against the code and the live site and ran the tests and the Docker setup.

**Reliance:** high for the text. The checking and the decisions were mine.

### Demo preparation and the milestone review (#36 to #40)

Before the demo I made five more changes: contributors shown by name with ten more sample crafts (#36), merging materials and the site name in the admin (#37), the welcome section (#38), "Remove photo" (#39) and the report list link (#40). For each, the assistant explained the change and drafted the code, the tests and a change log entry; I ran the tests, tried every change in the browser and on the deployed site, and made the branches, commits and merges. After the demo, it helped me sort the class's feedback into a plan (#41 to #57) and update the SRS, the other deliverables and the milestone review. Which feedback to take, drop or put on hold was my decision. #37 to #40 have log entries 19 to 22.

### Final milestone (#41 on)

The issues planned after the demo are logged again, one entry each (entry 23 on). I work the same way as for #20 to #31: the issue and its acceptance criteria first, then an explanation of what it needs, then building it with the assistant's snippets and drafts, the tests and the checks by me.

**Reliance:** high for the code and the text. Two of my own finds came from this period: the report list opened the craft instead of the report (#40), and after I capitalised the admin titles the next full test run showed two tests still expecting the old wording. A sample detail that described the loom instead of the huipil got past both of us; the class found it.

## Reliance at a glance

| Work | Issues | Reliance | How I checked it |
| --- | --- | --- | --- |
| Elicitation (site analysis, interviews) | #6 | None | – |
| Milestone 1 documents | #5, #7, #9 to #12, #16 | Moderate | Reread and changed against my notes and decisions |
| Project setup, PostgreSQL, settings | #8, #14 | Moderate | Ran the site, `check`, `migrate` |
| Models | #15, #17, #18, #19 | Moderate | Changed and rejected parts of the code (log entries 1 to 4), tests, admin checks |
| Pages, forms, moderation, storage, sample data, error pages | #20 to #31, #35 | High | Tests for every acceptance criterion, manual and axe checks, bugs fixed before merging (log entries 5 to 17) |
| Deployment | #32 | High (files) | Live checks on the deployed site, `check --deploy` (log entry 18) |
| Final deliverables, Docker, API docs | #34 | High (text) | Checked against the code and the site; tests, Docker run |
| Demo preparation, plan for the final milestone, milestone review | #36 to #40 | High | Tests, checks in the browser and on the deployed site (log entries 19 to 22); the feedback decisions were mine |
| Final milestone issues | #41 on | High | Tests for every acceptance criterion and checks by hand (log entries 23 on) |
| Scope and hosting decisions, photo choice, commits and merges | all | None | – |

## What I took from it

- **Passing tests don't prove an acceptance criterion.** The hidden-story bug got through tests that looked complete. Since then I checked each criterion by hand as well, and added a test whenever a manual check found something.
- **Ask for the explanation before the code.** In #15 I got finished files and spent my time changing them. From #20, asking first what the issue needs, and why, meant I understood the code before it existed, and could tell when a snippet didn't fit.
- **The assistant is confident when it's wrong.** It gave a wrong reason for alt text, an ordering that crashed, and a float that broke a decimal field. Each looked fine until it was run or checked.
- **Some answers can't come from it.** Whether a photo's licence is real, which host I could live with and what the interviewees meant all had to come from me.

All of the repository and its documents are my responsibility. Everything the assistant produced was read, run and checked by me before I committed it.
