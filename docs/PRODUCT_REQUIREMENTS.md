# Product requirements

## Problem and validation

Applicants repeatedly translate the same experience into different job descriptions. A missing term might indicate a genuine skill gap, an alias, or simply evidence omitted from a resume. Treating all three as missing skills invites misleading edits. The product should make that distinction visible.

**Feasibility assessment** — A structured profile, editable requirements, reproducible comparison and human approval can work locally with no hosted model. The hard parts are inconsistent document layouts, ambiguous experience requirements and keeping generated language faithful. Manual entry and review keep these failures recoverable. Demand and usability are hypotheses. No user interviews or market validation have been conducted.

Before expanding scope, invite five consenting testers across the groups below to use synthetic profiles and jobs. Ask them to explain a gap, correct one extraction and reject an unsupported edit unaided. Record task completion, correction count, time and confusion with employer scores. A proposed pilot gate is four of five completing the journey and zero unsupported exported claims. Investigate failures before adding more automation. This small sample guides design, not population estimates.

| User | Primary job to do | Evidence of value |
| --- | --- | --- |
| Student with coursework | Show a project against an internship requirement | Can point to a project bullet without calling it paid work |
| Graduate applying to several roles | Reuse verified facts across postings | Can open two different versions and recover the original |
| Working professional or career switcher | Identify transferable skills and gaps privately | Can distinguish unmentioned skills from missing experience and remove their data |

## MVP release boundary

English text, one private workspace per account, one job per comparison, local processing by default. No public profiles, employer ranking, job marketplace, OCR guarantee, automated applications or recruiter contact. User verification means a person confirmed a statement. The platform cannot authenticate credentials.

| ID and module | Required behavior | Acceptance example |
| --- | --- | --- |
| R1 · Identity | Register, log in, rotate and revoke sessions, manage settings, export and delete data | A second account cannot inspect the first account's data. Logout invalidates session access |
| R2 · Profile | Edit education, work and internships, technical and soft skills, projects with status, certifications, achievements, interests, roles and locations | A proposed project remains visible in planning and absent from qualifications |
| R3 · Resume | Validate text PDF and DOCX, extract editable sections with source spans, flag empty or duplicate sections, keep versions | A scanned file offers manual input. A mistaken date can be corrected before confirmation |
| R4 · Job | Paste authorized text, review title, company, responsibilities, required and preferred skills, keywords, experience, education and eligibility | A preferred tool can be reclassified before scoring |
| R5 · Compare | Show component scores, evidence, relevant projects, missing terms, gaps, warnings and actionable improvements | An unknown minimum is flagged for review. Every displayed estimate has an explanation |
| R6 · Tailor | Rank skills and projects, propose summary and bullet changes, show original and proposed text, approve or reject individually, preview and export one readable PDF template | Rejecting a changed bullet preserves the original. Reopening the approved version reproduces its content |

### Demonstration scenario

1. A synthetic graduate confirms a completed SQL project and an ongoing Python internship. A planned cloud course stays proposed.
2. A job requires Python and SQL and prefers Docker. The job editor shows where each requirement came from. A comparison distinguishes a missing resume mention from a skill absent in the whole profile.
3. The graduate approves moving the SQL project up, rejects an exaggerated ownership claim and downloads a version. No Docker experience or completed internship is inferred. The source version is unchanged.
4. Removing a source invalidates affected recommendations and retrieval results. Deleting the account makes old downloads and sessions inaccessible.

## Beyond MVP

| Phase | Module | Completion signal |
| --- | --- | --- |
| 5 | R7 · Navigator | Compare paths across software, backend, full stack, AI/ML, generative AI, analytics, data, cloud and DevOps. Show evidence-based readiness, gaps, estimated durations, verified links, tasks, project and certification suggestions and progress |
| 5 | R8 · Assistant | Answer using authorized profile, resume, job, roadmap, resource and available application history. Link citations to source excerpts or say evidence is insufficient |
| 6 | R9 · Interviews | Select difficulty and job, practice technical, behavioral, HR and project questions, receive rubric feedback and track sessions and preparation plans |
| 6 | R10 · Tracker | Synchronize board and sortable searchable table with status history, dates, contacts, notes, resume link and in-app follow-ups |
| 6 | R11 · Writing | Edit evidence-backed cover letters, recruiter emails, LinkedIn notes, internship responses, follow-ups and thank-yous. No send action |
| 6–7 | R12 · Analytics | Show volumes, status, response and interview rates, skill demand and gap trends, compatibility by scorer version, readiness and usage. Show denominators and suppress conclusions for small samples |
| 7 | R13 · Evaluation | Compare providers on a frozen synthetic set with quality, safety, retrieval, latency, tokens and cost where known |
| 5–7 | R3–R6 extensions | Authorized job uploads, semantic relevance, multiple templates, one and two pages, DOCX and LaTeX exports with isolated processing |

Google login, external model adapters, live streaming, advanced infrastructure and OCR are optional. None should block the local journey.

## Experience and release criteria

Public landing and auth lead to onboarding and a dashboard with the next incomplete step. From there users open profile, resume, job, comparison, tailoring, version preview and settings. Add navigation for roadmaps, chat, preparation, tracker and analytics only when integrated. Support mobile and desktop, keyboard operation, visible focus, labelled fields, light and dark themes, readable contrast and screen-reader status feedback. Pair loading skeletons with empty states, inline validation, retry actions and accessible save notifications. Preserve unsaved edits on recoverable errors.

Release the MVP after R1–R6 pass the [journey tests](TESTING.md). A portfolio release additionally requires R7–R13, a clean local installation, review of security and accessibility, and a reproducible synthetic demonstration. External deployment is opt-in. Track targets separately from measured results.
