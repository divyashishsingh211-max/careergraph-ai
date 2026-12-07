<div align="center">
  <img src="docs/assets/readme-banner.svg" alt="CareerGraph AI - Know your gap. Build your path. Meet your mentor." width="100%">
  <h1>CareerGraph AI</h1>
  <p><strong>Know your gap. Build your path. Meet your mentor.</strong></p>
  <p>A full-stack career intelligence platform for students who want an explainable next step, not another generic career quiz.</p>
  <p>
    <a href="https://github.com/divyashishsingh211-max/careergraph-ai/actions/workflows/ci.yml"><img src="https://github.com/divyashishsingh211-max/careergraph-ai/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=111827" alt="React 19">
    <img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  </p>
  <p>
    <a href="#quick-start">Quick start</a> ·
    <a href="https://careergraph-ai-ten.vercel.app">Live demo</a> ·
    <a href="docs/ARCHITECTURE.md">Architecture</a> ·
    <a href="docs/API.md">API</a> ·
    <a href="docs/TESTING.md">Testing</a> ·
    <a href="docs/DEPLOYMENT.md">Deployment</a>
  </p>
</div>

---

## What this project solves

Students often know the role they want but not **which skill to work on next**, **whether their
evidence is credible**, or **who can help them close the remaining gap**. CareerGraph AI connects
those questions into one workflow:

- turn a profile and resume into an evidence-aware skill inventory;
- compare it with a curated target occupation using a deterministic readiness metric;
- order missing skills by prerequisites rather than by guesswork;
- let the student verify skills with assessments and public GitHub evidence;
- match remaining gaps with alumni mentors;
- explain learning decisions with cited, curated sources.

The deterministic career logic remains authoritative. The optional language model can explain
retrieved evidence, but it cannot change stored skills, a readiness score or a roadmap order. Its
answer is validated for citations and links, not for factual truth.

**Project status:** local-development release with a hosted demonstration; backend, frontend
and PostgreSQL + Neo4j integration checks are configured in CI. The hosted demo runs on free tiers,
can cold-start, and has no uptime guarantee. It includes a redesigned responsive workspace and
seeded synthetic student/alumni accounts for the walkthrough. Credentials are shared privately and
never committed. See [Live demo](#live-demo) and the [honest limitations](#limitations-and-security).

## Live demo

- App: <https://careergraph-ai-ten.vercel.app>
- API health: <https://careergraph-ai-api-3f1w.onrender.com/health>
- API documentation: <https://careergraph-ai-api-3f1w.onrender.com/docs>

The documented deployment uses Vercel, Render and Neon PostgreSQL. Verify current deployment
health and configuration before presenting: the API can take tens of seconds to wake after idle.
If no OpenRouter key is configured, the advisor uses its deterministic cited fallback. GitHub
verification can return `503` when GitHub’s unauthenticated rate limit is exhausted.

The hosted database contains 10 synthetic student accounts and 5 synthetic alumni mentors for the
demonstration, with profiles, assessments, roadmaps and mentorship requests. Their credentials live
only in the local, gitignored `DEMO_CREDENTIALS.txt` file and are never published. All demo people
and organisations are synthetic. Do not enter real personal data into the hosted instance. See the
[demonstration runbook](docs/DEMO.md) for the production-data rules and walkthrough.

## Screenshots

These are real screenshots of the deployed application, captured with the seeded synthetic demo
accounts. No real user data, cookies, passwords or credentials are shown. The records are
synthetic and are not a claim about real students or employers.

<p align="center">
  <a href="docs/assets/screenshots/dashboard.png"><img src="docs/assets/screenshots/dashboard.png" alt="CareerGraph AI dashboard command center with readiness, target career, roadmap, evidence and mentorship panels" width="100%"></a>
</p>

<table>
  <tr>
    <td width="50%"><a href="docs/assets/screenshots/assessments.png"><img src="docs/assets/screenshots/assessments.png" alt="Assessment history with deterministic scores and per-skill feedback" width="100%"></a></td>
    <td width="50%"><a href="docs/assets/screenshots/career-gap.png"><img src="docs/assets/screenshots/career-gap.png" alt="Career gap analysis showing deterministic readiness and missing skills" width="100%"></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="docs/assets/screenshots/roadmap.png"><img src="docs/assets/screenshots/roadmap.png" alt="Prerequisite-ordered learning roadmap with progress" width="100%"></a></td>
    <td width="50%"><a href="docs/assets/screenshots/advisor.png"><img src="docs/assets/screenshots/advisor.png" alt="Grounded advisor answer with visible source citations" width="100%"></a></td>
  </tr>
</table>

<p align="center">
  <a href="docs/assets/screenshots/advisor-mobile.png"><img src="docs/assets/screenshots/advisor-mobile.png" alt="CareerGraph AI advisor on a mobile-width viewport" width="300"></a>
  <br>
  <em>Responsive advisor layout at 390px.</em>
</p>

Screenshot provenance and the synthetic-data note are documented in
[`docs/assets/README.md`](docs/assets/README.md).

## Feature overview

| Capability | Status | What is implemented |
| --- | --- | --- |
| Authentication and roles | Implemented | JWT login, bcrypt passwords, student/alumni/admin roles, protected routes |
| Interface and navigation | Implemented | Public top navigation; signed-in grouped sidebar with an accessible mobile drawer; data-driven dashboard command center and refreshed responsive pages |
| Student and alumni profiles | Implemented | Education, target role, skills, expertise, availability, completion score |
| Resume intelligence | Implemented | PDF/DOCX/TXT extraction, curated taxonomy matching, confidence and evidence, student-controlled review |
| Skill-gap analysis | Implemented | Occupations with weighted required/optional skills and per-skill contributions |
| Career readiness | Implemented | Deterministic weighted coverage, band, explanation and disclaimers |
| Occupation reference data | Implemented | Attributed ESCO 1.2.1 subset with genuine URIs and skills, plus an attributed O*NET 31.0 IT subset |
| Occupation recommendations | Implemented | Transparent TF-IDF lexical baseline over O*NET text, per-result evidence and a reproducible retrieval evaluation |
| Learning resources | Implemented | 43 curated skill profiles with official/free study links, practice projects and prerequisites, attached to roadmap steps |
| Live remote opportunities | Implemented | Cached, attributed Jobicy search with skill-overlap ordering; no invented listings when the provider is unavailable |
| Read-only MCP server | Implemented locally | Stdlib stdio JSON-RPC tools over curated datasets; no accounts, resumes or writes |
| Skill graph | Implemented | Curated prerequisites, bounded traversal, cycle checks, in-memory and optional Neo4j adapters |
| Learning roadmap | Implemented | Prerequisite-ordered steps, recommended study material, persisted progress, refresh and partial-roadmap warnings |
| Assessments | Implemented | Curated question bank, exact grading, per-skill review, weak-skill study guidance and evidence-only confirmation |
| GitHub evidence | Implemented | Public unauthenticated GitHub REST API, fork exclusion, deterministic detected-skill suggestions |
| LinkedIn | Self-declared only | URL is stored and never shown as verified |
| Alumni matching and mentorship | Implemented | Itemized deterministic ranking, requests, capacity-enforced acceptance |
| Grounded Career Advisor | Implemented | Local BM25 retrieval, cited sources, deterministic extractive answer and explicit refusal when unsupported |
| Optional LLM explanations | Optional | OpenRouter path with citation/link validation and fallback; no live provider key was available during release verification |
| PostgreSQL and Neo4j | Verified in CI | Live disposable service-container checks pass in GitHub Actions; local Docker Compose was not executed |
| Hosted demo | Live (free tier) | <https://careergraph-ai-ten.vercel.app> — Vercel frontend, Render API, Neon PostgreSQL; cold starts, shared rate limits and no uptime guarantee |

### What the advisor will not do

- It will not calculate or change readiness.
- It will not change stored profile skills or reorder a roadmap.
- It will not send stored resume text, profile names/emails, account IDs or tokens to a provider.
  The typed question itself is sent, so do not enter sensitive personal data in it.
- It rejects external links and requires valid citations, but citation validation is not a truth
  guarantee.
- If retrieval finds no supporting evidence, it will refuse to answer from unsupported sources.

## How it works

```text
Profile + resume evidence
        -> curated skill normalization
        -> weighted readiness against a target occupation
        -> missing skills + prerequisite graph
        -> deterministic learning roadmap
        -> assessments / GitHub evidence / mentor matching
        -> question + deterministic context + retrieved excerpts
        -> local BM25 answer or optional validated LLM explanation
```

The readiness metric is:

```text
readiness = round(100 * sum(importance weights of matched required skills)
                       / sum(importance weights of all required skills))
```

Presence counts; the self-reported level is shown but does not change the score. Optional skills
are informational and unknown skills neither help nor hurt. Readiness is **not** a probability of
employment, and the API returns that disclaimer with the result.

## Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="CareerGraph AI architecture: React frontend, FastAPI API, deterministic services, PostgreSQL/SQLite, optional Neo4j, curated corpus, and the grounded advisor with optional OpenRouter and citation validation" width="100%">
</p>

- **React 19 + Vite SPA** provides authenticated route guards, a responsive public/workspace shell,
  dashboard, resume review, gap analysis, roadmaps, assessments, verification, mentors and the
  advisor.
- **FastAPI** owns HTTP validation, JWT authentication and ownership/role boundaries.
- **Deterministic services** implement extraction, scoring, graph traversal, grading, ranking and
  roadmap ordering.
- **PostgreSQL or SQLite** stores application records; Alembic owns the schema history.
- **The skill graph** uses an in-memory backend by default and an optional Neo4j 5 adapter with the
  same algorithms. An unreachable Neo4j configuration falls back to memory.
- **The advisor** retrieves local curated excerpts with BM25. The optional OpenRouter explanation is
  accepted only after citation and link validation; otherwise the deterministic answer is returned.
- **GitHub Actions** runs backend, frontend and live-service integration checks.

The detailed component boundaries, request flows and fallback behavior are in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). The editable diagram is
[`docs/assets/architecture.svg`](docs/assets/architecture.svg).

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | React 19, Vite 8, React Router 7, Axios, Tailwind CSS v4 with a custom CSS design system |
| Frontend quality | Vitest, Testing Library, jsdom, oxlint |
| Backend | Python 3.11+ (release verified on 3.14), FastAPI 0.115, Pydantic v2, SQLAlchemy 2 |
| Database | SQLite for local development; PostgreSQL 16 for shared deployments |
| Migrations | Alembic |
| Graph | In-memory backend by default; optional Neo4j 5.24 adapter |
| Authentication | JWT (HS256) and bcrypt |
| Retrieval | Local lexical BM25 over a curated in-repo corpus |
| Optional explanation | OpenRouter-compatible chat provider, backend-only key, validation and fallback |
| GitHub evidence | Public unauthenticated GitHub REST API |
| CI | GitHub Actions; Python 3.14, Node 22, PostgreSQL and Neo4j service containers |

Versions come from `backend/requirements.txt` and `frontend/package.json`. Tailwind CSS is
integrated alongside a substantial custom CSS design system. The design tokens and shared components
live in `frontend/src/index.css`; the authenticated shell and dashboard composition live in
`frontend/src/app-shell.css`.

## Quick start

### Prerequisites

- Python 3.11+ (the release uses 3.14)
- Node.js 22+ and npm
- Git
- Optional: Docker only for local PostgreSQL/Neo4j containers

The default setup needs no Docker: SQLite and the in-memory graph work out of the box.

### 1. Clone and install the backend

#### Windows PowerShell

```powershell
git clone https://github.com/divyashishsingh211-max/careergraph-ai.git
cd careergraph-ai

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt

Copy-Item .env.example backend\.env
# Edit backend\.env: set a real SECRET_KEY before sharing the app.
```

#### macOS / Linux

```bash
git clone https://github.com/divyashishsingh211-max/careergraph-ai.git
cd careergraph-ai

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt

cp .env.example backend/.env
# Edit backend/.env: set a real SECRET_KEY before sharing the app.
```

### 2. Apply migrations and start the API

```bash
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

The default `.env.example` uses SQLite at `backend/careergraph_dev.db` and the in-memory skill graph.
The API is at <http://localhost:8000>, docs at <http://localhost:8000/docs> and health at
<http://localhost:8000/health>.

> If you already have a SQLite file created before Alembic was introduced, back it up first. It
> may not have an `alembic_version` table; do not reset or stamp it blindly.

### 3. Start the frontend

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to the backend at port 8000.

For a step-by-step local rehearsal, see the [demonstration runbook](docs/DEMO.md).

### 4. Optional synthetic demo data seeder

To populate 10 synthetic student accounts (3 ML Engineer, 2 Python Developer, 2 Data Analyst,
2 Full Stack Developer, 1 AI Engineer) and 5 synthetic alumni mentors with profiles, assessments,
roadmaps, and mentorship requests without touching existing users:

```bash
cd backend
# Preview planned inserts without writing
python scripts/seed_demo_data.py --dry-run

# Seed a local SQLite database only (check DATABASE_URL first)
python scripts/seed_demo_data.py
```

Generated passwords are stored locally in the gitignored `DEMO_CREDENTIALS.txt` file and are never
printed to the terminal or committed. Existing accounts with matching demo emails are skipped entirely,
including their profiles and relationships. A partially completed run will not fill in missing data for
existing accounts; use a fresh isolated demo database rather than modifying those users. PostgreSQL
requires `--confirm-production`; never use it against production without explicit approval. Keep the
credentials file private and do not use a shared machine. The hosted demo has already been seeded
after a reviewed dry-run; do not re-seed it without fresh approval.

### Optional PostgreSQL and Neo4j

The repository includes a development `docker-compose.yml`. It was not executed in the release
environment (Docker was unavailable); the live-service verification path is the CI integration job.
If you use it:

```bash
docker compose up -d
```

Then set a PostgreSQL URL in `backend/.env` and apply migrations:

```ini
DATABASE_URL=postgresql+psycopg2://careergraph:careergraph_pass@localhost:5432/careergraph_db
```

```bash
cd backend
python -m alembic upgrade head
python -m alembic check
```

Set `GRAPH_BACKEND=neo4j` and the `NEO4J_*` variables to use the graph adapter. Treat the Compose
passwords as development-only. See [DEVELOPMENT.md](docs/DEVELOPMENT.md) for full setup details.

## Configuration reference

Copy `.env.example` to `backend/.env` for local overrides. The backend also reads the project-root
`.env.local` written by `neon deploy`; `backend/.env` takes precedence. Never commit a real `.env`
or `.env.local`. The frontend has no secret configuration.

| Variable | Required? | Purpose | Safe example |
| --- | --- | --- | --- |
| `APP_NAME` | Optional | API metadata name | `CareerGraph AI` |
| `APP_VERSION` | Optional | Version string | `0.1.0` |
| `DEBUG` | Optional | Debug mode; use `False` outside local development | `True` |
| `ENVIRONMENT` | Optional | Environment label | `development` |
| `DATABASE_URL` | Required for the target environment | SQLAlchemy database URL | `sqlite:///./careergraph_dev.db` |
| `SECRET_KEY` | **Required** | JWT signing secret; generate per environment | `<random 64+ character hex value>` |
| `ALGORITHM` | Optional | JWT algorithm; keep `HS256` unless justified | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Optional | Token lifetime in minutes | `1440` |
| `CORS_ORIGINS` | Required for browser deployments | JSON array of allowed origins | `["https://app.example.com"]` |
| `GRAPH_BACKEND` | Optional | `memory` or `neo4j` | `memory` |
| `NEO4J_URI` | If using Neo4j | Bolt URI | `bolt://localhost:7687` |
| `NEO4J_USER` | If using Neo4j | Username | `neo4j` |
| `NEO4J_PASSWORD` | If using Neo4j | Password; keep it out of Git | `<test-only-password>` |
| `OPENROUTER_API_KEY` | Optional | Enables validated LLM explanations | `<provider key>` |
| `OPENROUTER_BASE_URL` | Optional | Provider-compatible base URL | `https://openrouter.ai/api/v1` |
| `LLM_MODEL` | Optional | Model identifier | `openai/gpt-4o-mini` |
| `LLM_TIMEOUT_SECONDS` | Optional | Provider timeout | `20` |
| `LLM_MAX_TOKENS` | Optional | Maximum generated tokens | `600` |
| `LLM_TEMPERATURE` | Optional | Sampling temperature | `0.2` |
| `RAG_TOP_K` | Optional | Maximum retrieved chunks | `6` |
| `RAG_MIN_SCORE` | Optional | Minimum retrieval score | `1.0` |

Generate a secret with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Security and deployment details are in [`docs/SECURITY.md`](docs/SECURITY.md) and
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Testing and quality

### Local commands

```bash
# Backend
cd backend
python -m pytest -q
python -m pytest -q tests/test_mcp_server.py
python scripts/import_esco_occupations.py --check
python scripts/import_onet_it_occupations.py --check
python scripts/evaluate_recommender.py --check
python scripts/smoke_api.py
python -m pip check

# Frontend
cd ../frontend
npm run lint
npm run test
npm run build
```

### Verified results

The current application-code verification (2026-12-07) recorded:

- **436 backend tests passed, 7 skipped.** The skips are the opt-in live PostgreSQL and Neo4j
  tests; those passed in the GitHub Actions integration job against disposable service containers.
  The seeding safety/idempotency tests also pass on Windows.
- **83 frontend tests passed across 13 Vitest files**, including 9 new tests for the authenticated
  app shell (role-specific navigation, active route, drawer, Tab trap, Escape/backdrop dismissal,
  focus restore and logout). Lint is clean and the production build succeeds.
- `pip check` reported no broken requirements and `npm audit --omit=dev` reported 0 vulnerabilities
  at the time of the run.
- ESCO/O*NET `--check` imports, `alembic check`, the recommender evaluation floors and a live local
  HTTP smoke flow all passed.
- Live PostgreSQL 16 migration/round-trip tests and Neo4j 5.24 adapter tests passed in the
  `integration` job.
- The redesigned interface was scanned with axe-core using WCAG 2 A/AA rules across **32 desktop
  and mobile page states**, including the open mobile drawer and both student and alumni shells:
  **0 violations**. Headless Edge verified every major page at 1440px and 390px.
- The production demo database was seeded after an explicit dry-run review: 10 students, 5 alumni,
  15 profiles, 10 assessments, 10 roadmaps and 6 mentorships, with 3 pre-existing non-demo users
  preserved. A second dry-run confirmed idempotency (`created=0`, all demo accounts reused).
- The final deployed frontend and API were live-verified against all 10 seeded students and 5 seeded
  alumni: every account loaded its dashboard and role-appropriate routes with **0 failures, 0
  unexpected console/network errors and no layout overflow**. Student 1 also exercised the real
  sign-in form, a cited advisor answer, the mobile drawer, reload persistence and logout.

The earlier pre-redesign release QA pass also recorded 115/115 student/alumni checks, 38/38 advisor
checks, 68/68 responsive checks and 0 axe-core WCAG A/AA violations across 16 page states. The former
hosted 20-workflow E2E covered registration/login, profile creation, resume upload and confirmation,
skill gap, recommendations, roadmap generation and progress, assessments, learning resources,
mentorship, opportunities, advisor fallback, CORS, SPA routing and persistence; GitHub verification
was the only external `503` because Render's shared IP hit GitHub's unauthenticated rate limit. None
of this is Firefox/Safari coverage, a Lighthouse result, a screen-reader session or formal WCAG
certification.

Inspect the latest CI run at
[Actions](https://github.com/divyashishsingh211-max/careergraph-ai/actions/workflows/ci.yml). The complete
matrix, opt-in integration setup and known gaps are in [`docs/TESTING.md`](docs/TESTING.md).

## Project structure

```text
careergraph-ai/
├── backend/
│   ├── alembic/                 # Revisions and migration environment
│   ├── app/
│   │   ├── data/                # Curated taxonomy, occupations, prerequisites, corpus
│   │   ├── database/            # SQLAlchemy engine and sessions
│   │   ├── models/              # ORM models
│   │   ├── routes/              # FastAPI endpoints
│   │   ├── schemas/             # Pydantic contracts
│   │   ├── services/            # Deterministic career logic and advisor
│   │   └── utils/               # JWT/password helpers
│   └── tests/                   # Pytest suite and opt-in live checks
├── frontend/
│   └── src/
│       ├── components/          # Shared UI and dashboard cards
│       ├── context/ hooks/      # Auth state and hooks
│       ├── pages/               # Route screens
│       └── services/api.js      # Single HTTP layer
├── docs/                        # Architecture, API, testing, security, deployment, assets
├── .github/workflows/ci.yml
├── .env.example
├── docker-compose.yml
└── CONTRIBUTING.md
```

## Limitations and security

- **Hosted demo is best-effort.** The Vercel frontend is public; the Render free API spins down when
  idle, so the first request can be slow. The demo has no uptime, support or data-retention
  guarantee. It currently contains synthetic seeded student/alumni accounts; demo credentials are
  shared privately and are never committed. Existing non-demo accounts are preserved. The Vercel
  project is currently CLI-deployed because Git auto-connect failed; pushes do not automatically
  update the frontend.
- **Optional paid LLM.** OpenRouter is disabled by default. A live provider call has not been
  verified without a key. If enabled, add gateway spend caps and monitoring; the in-process
  rate-limit bucket is coarse and there is no per-user LLM quota.
- **Opportunity listings are third party.** Jobicy results are cached, attributed and linked
  unchanged; CareerGraph AI does not verify employers, salaries or whether a listing is still open.
  The skill-overlap number is a deterministic coverage heuristic, not a hiring probability.
- **Learning links are curated, not accredited.** Completing a resource does not grant a
  certificate or prove competence, and external links are not automatically availability-checked.
- **Lexical retrieval, not semantic search.** The advisor uses a small curated corpus and BM25. It
  is not web search, embedding search or a general-purpose knowledge base. Paraphrases outside the
  query-expansion map may be refused.
- **Citation checks are not a truth oracle.** They reduce obvious fabrication; the displayed
  excerpts and limitations remain visible.
- **Evidence is suggested, not silently trusted.** Resume extraction, assessments and GitHub
  detection require review and confirmation. Assessments are not certifications. LinkedIn is
  self-declared and always unverified.
- **Live service coverage.** PostgreSQL and Neo4j are verified via CI service containers. Local
  Docker Compose was not executed in the release environment.
- **Browser coverage.** The redesigned interface was verified in headless Edge at 1440px and 390px
  and scanned with axe-core (WCAG 2 A/AA, 0 violations across 32 states). Firefox, Safari, iOS,
  Lighthouse and screen-reader testing are not claimed.
- **Authentication limitations.** JWT is stored in `localStorage`; there is no MFA, password reset,
  refresh-token rotation or per-user LLM quota. Public registration is limited to student/alumni
  roles and rejects `admin` with `422`. Application-level rate limits are per process, so a
  multi-worker deployment must also enforce shared limits at the proxy. The live Render service
  disables proxy trust because no stable proxy CIDRs are published, so its rate limits are keyed on
  Render's proxy address and shared across clients. Review
  [`docs/SECURITY.md`](docs/SECURITY.md) before a public deployment.

## License

**No license file is currently included.** Public visibility on GitHub does not itself grant
permission to reuse, modify or redistribute the code. The repository owner needs to choose a
license before the project can be described as open source. No license is invented here, and
contributors should not add one without the owner's decision.

## Contributing

Contribution guidance, branch/PR expectations, test requirements and secret-handling rules are in
[`CONTRIBUTING.md`](CONTRIBUTING.md). Bug reports and feature requests use the templates in
[`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API reference](docs/API.md)
- [Development setup](docs/DEVELOPMENT.md)
- [Testing and quality](docs/TESTING.md)
- [Read-only MCP server](docs/MCP.md)
- [Security](docs/SECURITY.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Demonstration runbook](docs/DEMO.md)
- [Changelog](CHANGELOG.md)
- [Documentation assets](docs/assets/README.md)

---

<div align="center">
  <p><strong>CareerGraph AI</strong> · Know your gap. Build your path. Meet your mentor.</p>
  <p><a href="https://github.com/divyashishsingh211-max/careergraph-ai">GitHub</a> · <a href="https://github.com/divyashishsingh211-max/careergraph-ai/issues">Issues</a> · <a href="docs/ARCHITECTURE.md">Docs</a></p>
  <p><em>Built to make career preparation explainable.</em></p>
</div>
