# Deliverables

Indigenous Crafts Showcase, SWE573 Software Development Practice, final milestone.

| | |
| --- | --- |
| Deployed site | <https://indigenous-crafts-uhi6.onrender.com> (the first visit after a quiet period takes about a minute) |
| API documentation | <https://indigenous-crafts-uhi6.onrender.com/api/docs/> (Swagger UI); usage scenarios in [API.md](API.md) |
| Repository | <https://github.com/cnblkGH/SWE573Repository> |
| Version | `main` at the final code submission, 6 December 2026 (after #57 and the final sample data), plus #58 (POST requests from the API documentation), added after the code freeze with the instructor's permission |
| Run it locally | `docker compose up --build`, then <http://localhost:8000> ([Installation.md](Installation.md)) |

| Date | Milestone |
| --- | --- |
| 1 December 2026 | MVP presentation (milestone review) |
| 6 December 2026 | Final code submission |
| 8 December 2026 | Final presentation |
| 11 December 2026 | Final report submission |

| Deliverable | File |
| --- | --- |
| Working, deployed, dockerized system | The deployed site above; `Dockerfile` and `docker-compose.yml` in the repository root |
| Requirements, updated to what was built | [SRS.md](SRS.md) |
| Design documents, updated to what was built | [Design.md](Design.md): data model, architecture, TD-01 to TD-11, the changes since the MVP |
| Requirement status, with links to the code, the tests and the deployed feature | [RequirementStatus.md](RequirementStatus.md) |
| API documentation (OpenAPI, Swagger UI) | [openapi.yaml](openapi.yaml), shown live at <https://indigenous-crafts-uhi6.onrender.com/api/docs/> |
| API usage scenarios: three cURL walkthroughs with their JSON responses | [API.md](API.md) |
| Test plan and results, with verbose output | [TestPlan.md](TestPlan.md), [test-results/unit-tests.txt](test-results/unit-tests.txt), [test-results/coverage.txt](test-results/coverage.txt) |
| Installation instructions, with Docker and system requirements | [Installation.md](Installation.md) |
| Individual contributions | [IndividualContributions.md](IndividualContributions.md) |
| AI usage | [AI_USAGE.md](AI_USAGE.md) |

The milestone 1 documents (requirements, data model, architecture, use cases, wireframes) are kept unchanged in [Documents/](../Documents/) as the record of the plan, together with the MVP milestone review ([mvp_milestone_review.md](../Documents/mvp_milestone_review.md)); the files here describe the system as it was built. Photo credits for the sample data are in [CREDITS.md](../CREDITS.md).

The demo accounts on the deployed site (`sample-zeynep`, `sample-craftsoutlet` and a staff account) have passwords that are not written in the repository; they are given with the submission. Locally you set them yourself in the admin ([Installation.md](Installation.md), section 3.2).
