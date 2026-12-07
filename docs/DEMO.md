# Demonstration runbook

This runbook is for the hosted college demonstration and for local rehearsals. The hosted demo is a
free-tier deployment, not a production service with an uptime guarantee.

## Hosted demo

| Component | Value |
| --- | --- |
| App | <https://careergraph-ai-ten.vercel.app> |
| API health | <https://careergraph-ai-api-3f1w.onrender.com/health> |
| API docs | <https://careergraph-ai-api-3f1w.onrender.com/docs> |
| Database | Neon PostgreSQL, `production` branch |

The hosted database contains **10 synthetic student accounts** and **5 synthetic alumni mentors**
created by `backend/scripts/seed_demo_data.py`, alongside a small number of pre-existing non-demo
accounts that were not modified. The seeded records include profiles, 10 assessment attempts, 10
roadmaps and 6 mentorship requests. All demo names, profiles and companies are synthetic.

Sign-in credentials are stored only in the local, gitignored `DEMO_CREDENTIALS.txt` file. They are
deliberately not printed by the seeder, committed to Git or included in this documentation. Share
them privately with the examiner only if needed. Do not put real personal data into the hosted app.

### Production data rules

- Do **not** re-run the seeder against production unless the owner explicitly approves it and has
  reviewed a fresh dry-run.
- The seeder is idempotent by email: an existing demo account is skipped entirely, including its
  profile and relationships. A partial run does not repair an existing account.
- The seeder never resets data. It creates missing demo records only and preserves unrelated users.
- Never commit `DEMO_CREDENTIALS.txt`, `.env.local`, database dumps or uploaded resumes.

## Before the demonstration

1. Open `/health` and confirm `status: ok` and `database: connected`. The Render free tier can take
   tens of seconds to wake after idle, so do this a few minutes early.
2. Open the Vercel URL and confirm the redesigned public landing page loads.
3. Sign in with one student account and one alumni account from the credentials file. Confirm the
   dashboard shows seeded evidence rather than an empty state.
4. Keep a second browser profile or a private window ready for the alumni side of the mentorship
   flow.
5. Expect external limits: GitHub verification may return `503` when GitHub's unauthenticated rate
   limit is exhausted, and Jobicy opportunities may be unavailable. Neither is a core-workflow
   failure.

## Suggested examiner walkthrough

The signed-in workspace uses a grouped sidebar: **Overview**, **Plan your path**, **Build evidence**
and **Community** for students; alumni see **Overview** and **Mentoring**. On a narrow screen the
sidebar becomes a drawer opened from the top bar.

1. **Landing and sign-in.** Show the public landing page, then sign in as a student. Point out the
   dashboard command center: readiness ring, target career, evidence metrics, roadmap and mentorship
   summary. Explain that every figure comes from stored profile evidence — missing data is shown as
   an empty state, not as a fabricated zero.
2. **Profile evidence.** Open **Profile**. Review the target role, skills and profile-strength
   indicator. Explain that self-reported skills and resume suggestions require confirmation.
3. **Resume intelligence.** Open **Resume**, upload the synthetic
   [TXT resume](assets/synthetic-resume.txt), and review extracted skills and evidence before
   confirming. The seeded accounts intentionally have no uploaded resumes, so this is a live demo of
   the student-controlled review step.
4. **Skill gap.** Open **Skill gap**. Select the target occupation and explain the deterministic
   weighted readiness score. Emphasise that it is coverage of required skills, not a hiring
   probability. Optional skills are informational.
5. **Roadmap.** Open **Learning roadmap**. Show prerequisite ordering, curated study resources and
   progress. Change a step's status, refresh the page and confirm persistence.
6. **Assessments.** Open **Assessments** and take a short skills check. Show exact grading, per-skill
   feedback and the distinction between a completed attempt and confirmed evidence.
7. **Career advisor.** Open **Career advisor** and ask a question grounded in the stored gap or
   roadmap. Inspect the cited sources and the limitation notice. Without an LLM key the answer uses
   the deterministic extractive fallback; the LLM cannot change scores or roadmap order.
8. **GitHub verification.** Open **Verification** and optionally analyse a public GitHub account.
   Explain fork exclusion and that detected skills are suggestions, not proof of ability. Rate limits
   may block this step.
9. **Mentorship.** Open **Mentors** as the student and show deterministic match factors, capacity and
   existing request status. Sign in as the seeded alumni account that owns a pending request, accept
   or decline it, then return to the student to show the persisted status. The seeded requests
   already include a mixture of statuses.
10. **Honest close.** Mention the limits: the advisor is lexical retrieval, LinkedIn is
    self-declared, learning links are curated rather than accredited, and the free-tier deployment
    can cold-start.

## Local rehearsal

Use an isolated local database for rehearsals. From the repository root, install dependencies as
shown in the [README](../README.md), then (on Unix-like shells):

```sh
cd backend
export DATABASE_URL=sqlite:///./demo.sqlite
python -m alembic upgrade head
python scripts/seed_demo_data.py --dry-run
python scripts/seed_demo_data.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal run `cd frontend && npm ci && npm run dev` and open the Vite URL. A fresh
database produces 10 students, 5 alumni, 10 assessment attempts, 10 roadmaps and 6 mentorship
requests. Existing matching accounts are skipped, not repaired, and a re-run does not duplicate
records.

A local rehearsal is not production verification. Before the live demonstration, repeat the
hosted checklist above on the actual deployment. Render's free tier can cold-start, so wake the API
early. Never seed Neon or any other shared production database without explicit authorisation and a
reviewed dry-run.
