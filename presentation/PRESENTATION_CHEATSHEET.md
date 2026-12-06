# CareerGraph AI — Presentation Cheat Sheet

## Verified Status (31 Oct 2026)

- Repository: `RudraPratap01/careergraph-ai` — public, default branch `main`
- Local `HEAD` = `origin/main` = `a7f6a2e`
- Working tree: clean except the new untracked `presentation/` folder
- Latest GitHub Actions run on `a7f6a2e`: **CI success**
- Open GitHub issues: **0**
- Presentation: **10 slides**, widescreen 16:9, speaker notes included
- No hosted demo and no live OpenRouter key are claimed

---

## 30-Second Pitch

CareerGraph AI is a full-stack career intelligence platform for students. Instead of giving generic career advice, it turns a target role into an explainable next step: it measures the skill gap, orders learning by prerequisites, verifies evidence through assessments and public GitHub work, matches alumni mentors, and explains recommendations with cited sources. The core logic is deterministic; the optional language model only explains retrieved evidence and cannot change scores or roadmap order.

---

## The Problem

Students do not lack career content. They lack clarity.

1. **Skill noise** — too many courses and opinions; no weighted view of what matters for one role.
2. **Weak evidence** — self-reported skills and generic quizzes do not prove capability.
3. **Disconnected guidance** — mentors are hard to find, and advice is rarely tied to a specific gap.

**Core question:** How can a student turn a career goal into an explainable, evidence-backed next step?

---

## The Solution

One traceable workflow:

**Profile + resume → weighted readiness → prerequisite roadmap → verified evidence → mentor match → cited explanation**

What makes it different:

- Readiness is **weighted coverage**, not a hiring probability.
- Skills require **provenance**: resume, assessment or GitHub evidence.
- Roadmaps respect **prerequisites**.
- Mentor matching is **deterministic and gap-aware**.
- The advisor is **grounded in sources**, with validation and local fallback.

---

## Technical Approach

- **Frontend:** React 19, Vite 8, React Router 7, Axios, Tailwind v4 + custom CSS
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, JWT + bcrypt
- **Data:** SQLite locally; PostgreSQL 16 verified in CI service containers
- **Skill graph:** in-memory default; Neo4j 5.24 adapter verified in CI
- **Retrieval:** local BM25 over a curated career corpus
- **Optional AI:** OpenRouter explanation path behind citation/link validation, with deterministic extractive fallback
- **Quality:** Pytest, Vitest + Testing Library, oxlint, production build, GitHub Actions

### Architecture in one line

React SPA → FastAPI API → deterministic services → relational/graph/corpus data; optional LLM only for explanation.

### Critical design rule

**The model explains. It does not decide.**

---

## Verified Results

| Evidence | Result |
|---|---|
| Backend tests | 334 passed, 7 opt-in live-service skips |
| Frontend tests | 60 passed across 10 Vitest files |
| GitHub Actions | 3/3 jobs green on latest `main` commit |
| npm audit | 0 high-severity findings |
| Chrome QA | 115/115 journey; 38/38 advisor; 68/68 responsive |
| Accessibility scan | 0 axe-core violations (not a WCAG certification) |

Important interpretation: these are **engineering verification results**, not user-adoption or employment-outcome metrics.

---

## Honest Limitations

- No hosted or production deployment yet.
- No live OpenRouter call; provider path tested with deterministic fakes.
- Lexical BM25 retrieval, not semantic/vector search.
- Browser QA is Chrome-only; no formal WCAG certification.
- Production hardening pending: registration role assignment, auth throttling, license.
- PostgreSQL and Neo4j were verified through CI service containers; local Docker Compose was not executed.

---

## Future Scope

1. Hosted, monitored deployment with a real demo.
2. Hybrid retrieval: embeddings plus BM25 reranking.
3. Mentor scheduling, notifications and richer alumni workflows.
4. Recruiter/placement view with explicit consent.
5. Formal accessibility, security and LLM-provider evaluation.

---

## Slide-by-Slide Talk Track

1. **Title** — “CareerGraph AI helps students stop guessing and get one clear next step.”
2. **Problem** — “Too much advice, no clear next step.” Three questions: what to learn, how to prove it, who can help.
3. **Solution** — “One plan, not five tabs.” Old way vs CareerGraph way.
4. **How it works** — six short steps: profile, gap, roadmap, proof, mentor, sources.
5. **Architecture** — React → FastAPI → core logic → data; optional AI only explains.
6. **Stack** — React, FastAPI, PostgreSQL, BM25, Neo4j, Pytest/Vitest, GitHub Actions.
7. **What it looks like** — point at the dashboard, weighted gap and cited advisor screenshots.
8. **What is working** — 334 backend tests, 60 frontend tests, 3/3 CI jobs, 0 high-severity npm issues.
9. **What's next** — no hosted demo or live AI yet; future: hosting, semantic search, mentor scheduling, audits.
10. **The takeaway** — “Measure the gap. Prove the skill. Explain the advice.” Then invite questions.

---

## Likely Q&A

**Is the readiness score AI-generated?**  
No. It is deterministic weighted coverage of required skills, with explanations and disclaimers. It is not a probability of getting a job.

**Where is the AI?**  
The advisor can use an optional LLM to explain retrieved evidence. The model cannot change stored skills, scores or roadmap order.

**What happens without an API key?**  
The advisor uses a deterministic extractive answer from the local corpus and returns cited sources.

**Why not just use ChatGPT?**  
A chatbot does not maintain a student’s evidence trail, prerequisite order, mentor matching or reproducible readiness calculation.

**Did you test it?**  
Yes: 334 backend tests, 60 frontend tests, migration checks, live PostgreSQL/Neo4j CI jobs, frontend build/lint, and Chrome-based journey checks.

**Is it deployed?**  
Not yet. It is a locally runnable, CI-verified project. A hosted deployment is future scope.

**What is the biggest limitation?**  
The current retrieval is lexical rather than semantic, and the release has not been hardened for public production.

**What would you build next?**  
Managed deployment, hybrid retrieval, mentor scheduling, recruiter view with consent, and formal audits.

---

## Do Not Claim

- A hosted demo or production deployment
- A live OpenRouter generation
- That readiness predicts employment
- That the system is formally WCAG certified
- That local Docker Compose was executed
- That the repository has a license
- That the advisor’s citations guarantee truth
