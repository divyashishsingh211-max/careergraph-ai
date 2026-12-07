# Testing

The project uses deterministic unit/API tests, opt-in live-service integration tests, and a
Chrome-only browser QA harness kept outside the repository. The repository does not claim a
coverage percentage, a formal accessibility certification or a live LLM-provider test.

## Test matrix

| Area | Tool | Where it runs | External services |
| --- | --- | --- | --- |
| Backend units, API behavior, security regressions, journey tests | Pytest | Local and CI | None |
| Frontend components, state, routing and accessibility-oriented assertions | Vitest + Testing Library | Local and CI | None |
| Frontend lint | oxlint | Local and CI | None |
| Frontend production build | Vite | Local and CI | None |
| Alembic migration/model consistency | Alembic | Local and CI | Database |
| Live PostgreSQL schema and round trip | Pytest opt-in | CI service container; local when configured | PostgreSQL 16 |
| Live Neo4j seeding/traversal/lifecycle | Pytest opt-in | CI service container; local when configured | Neo4j 5.24 |
| Real-browser workflow and responsive smoke checks | Playwright Core + Google Chrome | Release QA on the maintainer machine | Running app; synthetic data |
| Hosted deployment HTTP E2E and headless-Edge auth flow | Pytest + httpx, Playwright Core + Microsoft Edge | Verified 2026-12-07 against production | Neon PostgreSQL, Render, Vercel; synthetic accounts |
| Automated accessibility scan | axe-core in Chrome | Release QA | Running app |

## Backend tests

From `backend/`:

```bash
python -m pytest -q
```

The ordinary suite uses SQLite/in-memory services. The live PostgreSQL and Neo4j tests skip
cleanly unless their opt-in environment variables are configured. The current application-code
suite records **436 passed, 7 skipped**. The seven skips are the two PostgreSQL and five Neo4j
opt-in tests; those passed in the GitHub Actions `integration` job against disposable service
containers. The additions since the previous baseline cover production configuration validation,
upload spoofing/error hygiene, public-profile privacy, dataset integrity, the occupation
recommendation API and evidence, learning-resource endpoints and roadmap attachment, assessment
weak-skill guidance, rate limiting/security headers, Jobicy opportunity normalization and caching,
and the read-only MCP server. The demo-seeder safety suite is also verified on Windows (including
the POSIX-only file-mode assertion guard).

Useful focused runs:

```bash
python -m pytest -q tests/test_phase7_career_intelligence.py
python -m pytest -q tests/test_journey_e2e.py
python -m pytest -q tests/test_security_regressions.py
python -m pytest -q tests/test_rate_limiting.py
python -m pytest -q tests/test_opportunities.py
python -m pytest -q tests/test_learning_resources.py
python -m pytest -q tests/test_mcp_server.py
python scripts/evaluate_recommender.py --check
python scripts/smoke_api.py
```

The advisor tests inject a deterministic fake LLM client to exercise request construction,
citation/link validation, fallback and prompt privacy. They do not establish that a live OpenRouter
model produced an answer.

### PostgreSQL opt-in

Apply the migrations to a **disposable** test database, then provide its URL:

```bash
# From backend/
export DATABASE_URL="postgresql+psycopg2://careergraph:password@localhost:5432/careergraph_test"
python -m alembic upgrade head
export POSTGRES_TEST_URL="$DATABASE_URL"
python -m pytest -q tests/test_postgres_integration.py
```

On Windows PowerShell, use `$env:DATABASE_URL = "..."` and
`$env:POSTGRES_TEST_URL = $env:DATABASE_URL`. Do not point these tests at a database containing
data you care about.

### Neo4j opt-in

The live Neo4j test deletes `:Skill` nodes in the target database as part of its clean-seeding
setup. The write opt-in is deliberate:

```bash
export NEO4J_TEST_URI="bolt://localhost:7687"
export NEO4J_TEST_USER="neo4j"
export NEO4J_TEST_PASSWORD="test-only-password"
export NEO4J_TEST_ALLOW_WRITE="true"
python -m pytest -q tests/test_neo4j_integration.py
```

On PowerShell, use `$env:NEO4J_TEST_URI = "..."` and so on. Never enable
`NEO4J_TEST_ALLOW_WRITE` against a graph containing real data.

## Frontend tests

From `frontend/`:

```bash
npm ci
npm run lint
npm run test
npm run build
```

The last release validation of the application code recorded **83 passing frontend tests across
13 Vitest files**, a clean lint run and a successful production build. `pip check` and
`npm audit --omit=dev` were also clean at the time of the run.

Coverage includes authentication pages, navbar behavior, the authenticated app shell (role-specific
navigation, active route, mobile drawer, Escape/backdrop dismissal and logout), dashboard honest
empty/error states, resume review and provenance preservation, readiness and gap selection, O*NET
suggestion rendering and no-data fallback, live opportunity attribution/empty-state handling,
roadmap ordering/progress and curated study links, GitHub verification, assessments, mentor matching
and requests, and advisor loading/success/error/empty states.

## Migrations and dependency consistency

From `backend/`:

```bash
python -m alembic upgrade head
python -m alembic check
python -m pip check
```

The model/migration consistency check is part of both the local verification sequence and the CI
`backend` job. Use a disposable database when checking a schema you do not intend to alter.

Frontend dependency audit:

```bash
cd frontend
npm audit
```

Audit results depend on the current advisory database; do not treat a historical "clean" result as
a permanent guarantee.

## GitHub Actions

The workflow at [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) has three jobs:

1. **Backend** - installs pinned Python requirements on Python 3.14, runs the Pytest suite against
   SQLite, applies Alembic migrations to a disposable SQLite file and runs `alembic check`.
2. **Frontend** - installs with `npm ci` on Node 22, runs lint, Vitest and the production build.
3. **Live PostgreSQL + Neo4j integration** - starts disposable PostgreSQL 16 and Neo4j 5.24
   service containers, applies migrations to PostgreSQL, runs the PostgreSQL round-trip tests and
   runs the live Neo4j adapter tests with write access limited to the disposable graph.

The workflow uses read-only repository permissions. Inspect the latest run for `main` at
<https://github.com/divyashishsingh211-max/careergraph-ai/actions/workflows/ci.yml>.

## Browser QA record

The redesigned interface was verified on 2026-12-07 with Playwright Core and headless Microsoft Edge:

- 32 student, alumni and public page states at 1440px and 390px, including the open mobile drawer;
- every major route rendered against seeded data with no layout overflow or console exceptions
  beyond the expected optional `/resume/latest` 404;
- axe-core scan using WCAG 2 A/AA rules: **0 reported violations** after fixing two contrast issues
  on the profile page (selected-role chip and alumni availability helper text).

The final hosted deployment was also verified on 2026-12-07 against app commit `e6e0b49` and Vercel
deployment `dpl_7RkvSSwZ8vrA9RUqdkioTaSGGUSF`:

- all 10 seeded student accounts and 5 seeded alumni accounts signed in, loaded the data-driven
  dashboard with exactly four metric tiles, and visited their role-appropriate routes with a
  non-empty `h1`;
- student 1 used the real sign-in form, asked a cited advisor question, opened the mobile drawer at
  390px, reloaded the dashboard, logged out and confirmed that a protected route redirects to
  `/login`;
- students 2-10 and alumni 1-5 used fresh API sessions to sweep profile, resume, skill gap, roadmap,
  assessments, mentorship and (for students) verification and advisor pages; alumni checked their
  requests and profile;
- the sweep recorded **0 failures, 0 unexpected console/page errors, 0 401/403/429/5xx responses and
  no horizontal overflow** at 1440px. Requests were paced to stay inside the hosted per-IP limits;
- the `/verification` page was checked for structure only; live GitHub evidence remains dependent on
  GitHub's unauthenticated rate limit.

An earlier pre-redesign Chrome-only release QA pass was performed against a throwaway SQLite
database and the Vite dev server using synthetic accounts:

- 115/115 checks in the student/alumni journey;
- 38/38 advisor checks at 1440px and 390px;
- 68/68 responsive checks at 390, 768, 1024 and 1440px;
- 16 page states scanned with axe-core using WCAG 2 A/AA rules, with 0 reported violations.

These were verification tools kept outside the repository, not a committed browser-test suite.
They do not constitute Firefox/Safari coverage, Lighthouse results, a screen-reader session or a
formal WCAG conformance certification. README screenshots were recaptured from the redesigned app
with synthetic demo records on 2026-12-07.

## Documentation checks

Documentation changes should be checked with:

- an internal link/asset existence check;
- XML validation for `docs/assets/*.svg`;
- Markdown fence/link review;
- `git diff --check` for whitespace errors;
- a staged-file review for secrets, databases, caches, build output and browser artifacts.

The repository does not currently include a Markdown lint or link-checker dependency. Do not add a
passing badge for either without wiring a real check.

## Known gaps

- No live OpenRouter generation has been verified because no provider key is available. The
  optional path is covered with an injected fake client, and the local fallback is verified.
- Docker Compose was not executed in the release environment. PostgreSQL and Neo4j were verified
  through GitHub Actions service containers.
- Browser QA is Chrome-only. No Firefox, Safari, iOS, Lighthouse or screen-reader run is claimed.
- There is no coverage service or coverage threshold configured.
- There is a free-tier hosted demonstration, but no uptime history, SLA or long-term retention is
  claimed. Its API can cold-start and its rate limits are shared because Render publishes no stable
  proxy CIDRs.
- The test suite does not cover a production reverse proxy, TLS, database failover or backup
  restore. Those are deployment responsibilities.
- Rate-limit state is per process and is not shared across workers or replicas.
- The MCP server is a local stdio process with no network authentication; it is not tested as a
  remote or multi-tenant service.
- Live Jobicy availability is external. Tests use fixtures for provider failures; one successful
  live request is exercised by the optional smoke script, not by the unit suite.

## Related documentation

- [Development](DEVELOPMENT.md)
- [Architecture](ARCHITECTURE.md)
- [MCP server](MCP.md)
- [Security](SECURITY.md)
- [Deployment](DEPLOYMENT.md)
