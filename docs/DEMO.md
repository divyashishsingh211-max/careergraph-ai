# Demonstration runbook

Use an isolated local database for rehearsals. Nothing in these steps requires
writing to production. From the repository root, install the dependencies as
shown in the [README](../README.md), then (on Unix-like shells):

```sh
cd backend
export DATABASE_URL=sqlite:///./demo.sqlite
python -m alembic upgrade head
python scripts/seed_demo_data.py --dry-run
python scripts/seed_demo_data.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, run `cd frontend && npm ci && npm run dev`. Open the
local Vite URL. The default local credentials file is `DEMO_CREDENTIALS.txt`
in the repository root; it is gitignored and contains private passwords. Do
not share or commit it. A fresh database produces 10 students, 5 alumni, 10
assessment attempts, 10 roadmaps and 6 mentorship requests. Existing matching
accounts are skipped, not repaired. A re-run does not duplicate records.
Seeder-created accounts have profiles but no uploaded resumes: use a synthetic
[sample synthetic TXT resume](assets/synthetic-resume.txt) for the upload portion, or supply your own synthetic PDF, DOCX or TXT file.

## Suggested examiner walkthrough

1. Sign in as a student using the local credentials file. Review profile skills
   and target role; upload a synthetic resume and review suggestions before
   confirming them.
2. Open Career Analysis to explain the curated weighted readiness score. Show
   O*NET lexical recommendations separately: their similarity is not a hiring
   probability. Jobicy results require an available external service.
3. Open the roadmap, change a step's status, refresh and verify persistence.
   Take an assessment and view its result and history.
4. Ask the advisor a question and inspect citations. Explain that the local
   fallback uses lexical retrieval and deterministic application data; an LLM
   explanation depends on configuration.
5. Open Mentors and send a request if a suitable mentor is available. Sign out,
   sign in as that alumni account, and accept or decline the request. Refresh
   and revisit as the student to show persisted status. Existing seeded requests
   already have a mixture of statuses; avoid treating synthetic people as real.
6. GitHub analysis uses the public GitHub API and may be rate limited. Review
   suggestions rather than describing them as proof of ability.

A local rehearsal is not production verification. Before a live demo, check
`/health`, browser connectivity and a full student/alumni walkthrough on the
actual deployment. Render's free tier can cold-start. Never seed Neon or any
other shared production database without explicit authorization.
