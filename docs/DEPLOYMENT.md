# Deployment

CareerGraph AI has a live public deployment (re-verified 2026-12-07) as well as the local,
CI-verified application described below. The hosted instance runs on free tiers and has no uptime
or support guarantee; the first request after an idle period can take tens of seconds while Render
starts the API. Treat it as a demonstration, not a production SLA.

## Live deployment

| Component | Live value |
| --- | --- |
| Frontend | <https://careergraph-ai-ten.vercel.app> (Vercel, Vite) |
| API | <https://careergraph-ai-api-3f1w.onrender.com> (Render, Singapore, free plan) |
| Health | <https://careergraph-ai-api-3f1w.onrender.com/health> |
| API documentation | <https://careergraph-ai-api-3f1w.onrender.com/docs> |
| Database | Neon PostgreSQL, `production` branch |

- Render deploys the `main` branch automatically. The hosted stack was live-verified on 2026-12-07
  against app commit `e6e0b49`: all 10 seeded student accounts and 5 seeded alumni accounts loaded
  their dashboards and role-appropriate routes with no functional, console, network or layout
  failures. Later commits trigger a new Render deploy.
- The Vercel project is currently deployed with the Vercel CLI from `frontend/`. GitHub
  auto-connect failed during setup, so a push does **not** create a Vercel deployment until Git
  integration is connected. Because the CLI deploy already runs from `frontend/`, the project's
  Root Directory is left automatic; setting it to `frontend` as well makes the CLI look for
  `frontend/frontend` and fails. If Git integration is connected later, set Root Directory
  `frontend`, framework Vite, install command `npm ci`, build command `npm run build` and output
  directory `dist`.
- `VITE_API_URL` is the API origin only
  (`https://careergraph-ai-api-3f1w.onrender.com`, no `/api` suffix), and `CORS_ORIGINS` contains
  only `https://careergraph-ai-ten.vercel.app`.
- The production database is the Neon `production` branch. Runtime traffic uses the pooled
  connection URL; Alembic uses the unpooled URL for the same database.
- The live API uses `GRAPH_BACKEND=memory` and has no OpenRouter key, so the advisor returns its
  deterministic cited fallback. GitHub verification depends on GitHub's public API and can return
  `503` when Render's shared IP is rate-limited.
- The frontend uses the redesigned public/workspace layout: a top navigation for marketing and auth
  pages, and a grouped sidebar with an accessible mobile drawer for signed-in pages.
- The hosted database contains synthetic demo records created after an explicitly approved dry-run.
  Do not seed it again without fresh approval. All demo credentials remain local and gitignored.

## Hosted demo data

The production Neon branch was seeded on 2026-12-07 with synthetic demonstration records:

| Record | Count |
| --- | --- |
| Student accounts | 10 |
| Alumni mentor accounts | 5 |
| Student/alumni profiles | 15 |
| Assessment attempts | 10 |
| Learning roadmaps | 10 |
| Mentorship requests | 6 |

Three pre-existing non-demo accounts were preserved and were not modified. The seeder was run only
after a reviewed dry-run and explicit owner approval. Credentials were written to the local,
gitignored `DEMO_CREDENTIALS.txt`; no demo password is printed by the seeder or committed.

A follow-up dry-run confirmed idempotency: every demo email was reused and no related record was
created again. The seeder skips an existing demo account entirely, including its profile and
relationships, so a partial run will **not** repair or backfill that account. It never resets data.
Do not run it against production again without a fresh reviewed dry-run and explicit approval, and
never use destructive resets or truncation on this database.

## Supported architecture

```text
Browser
  -> Vercel static site (React dist/, SPA fallback)
  -> HTTPS JSON API at VITE_API_URL (no /api suffix)
  -> Render FastAPI process
       -> Neon PostgreSQL (pooled runtime, unpooled migrations)
       -> optional Neo4j
       -> optional OpenRouter
       -> local curated corpus (inside the image)
```

In local development the frontend requests `/api/...` and Vite rewrites `/api` to
`http://localhost:8000`. The deployed frontend instead calls the absolute `VITE_API_URL` origin;
do not append `/api` to that value. The Docker/nginx path below still proxies `/api/` and remains
supported for self-hosting. Do not expose the Vite development server.

## Environment

Set these values in the server environment or a managed secret store. See
[`.env.example`](../.env.example) and [DEVELOPMENT.md](DEVELOPMENT.md) for the full reference.

Required for a shared deployment:

- a strong `SECRET_KEY`;
- the production `DATABASE_URL` (pooled for runtime);
- `DATABASE_URL_UNPOOLED` for Alembic, pointing at the same database;
- exact `CORS_ORIGINS` for the frontend origin (a JSON array, not a wildcard);
- `DEBUG=False` and `ENVIRONMENT=production`;
- `VITE_API_URL` at frontend build time: the API origin only, with no `/api` suffix. It is public
  configuration, not a secret.

Optional:

- `GRAPH_BACKEND=neo4j` plus `NEO4J_URI`, `NEO4J_USER` and `NEO4J_PASSWORD`;
- `OPENROUTER_API_KEY` for explanations that use the validated optional LLM path;
- provider tuning variables such as `LLM_MODEL`, `LLM_TIMEOUT_SECONDS`, `RAG_TOP_K` and
  `RAG_MIN_SCORE`;
- rate-limit tuning: `RATE_LIMIT_ENABLED`, the `RATE_LIMIT_*_LIMIT` /
  `RATE_LIMIT_*_WINDOW_SECONDS` pairs, `TRUST_PROXY_HEADERS` and `TRUSTED_PROXY_IPS`.

Keep the pooled and unpooled database URLs paired to the same Neon database. Do not put any
secret in frontend source or a public build-time environment file; `VITE_API_URL` is the only
frontend build-time value and it contains no credentials.

## Rate limiting and proxy headers

The API has an in-process sliding-window limiter (authentication, uploads, advisor, writes and the
general API). It returns `429` with `Retry-After`. The state is per process and is lost on restart,
so a multi-worker or multi-replica deployment must also enforce shared limits at the reverse proxy.

If a trusted reverse proxy sets `X-Forwarded-For`, enable `TRUST_PROXY_HEADERS=true` and list only
that proxy's addresses/CIDRs in `TRUSTED_PROXY_IPS`. The app walks the forwarded chain from right to
left and uses the nearest untrusted hop, so client-supplied left-most entries are ignored. Do not
enable proxy trust when clients can reach the API directly, because they could forge their
rate-limit key. The nginx configuration forwards the original client address.

The live Render service deliberately sets `TRUST_PROXY_HEADERS=false` because Render does not
publish stable proxy CIDRs. Rate limits are therefore keyed on Render's proxy address and are
shared across clients rather than enforced per client. That is the secure fallback: trusting
arbitrary `X-Forwarded-For` values would let a client choose its own rate-limit key. If per-client
limits are required, put the API behind a proxy with documented CIDRs or enforce shared limits at
the platform/WAF layer, then enable proxy trust only for those exact addresses.

## Build and run

### Backend

From `backend/`:

```bash
python -m venv .venv
source .venv/bin/activate          # Linux/macOS
# .venv\Scripts\Activate.ps1       # Windows PowerShell
python -m pip install -r requirements.txt
python -m pip check

# Run this against a backed-up target database.
python -m alembic upgrade head
python -m alembic check

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Use a process supervisor or container runtime in production. The repository does not include a
production WSGI/ASGI compose file, TLS terminator, secret manager or autoscaling configuration.

### Frontend

From `frontend/`, set the API origin at build time:

```bash
npm ci
VITE_API_URL=https://careergraph-ai-api-3f1w.onrender.com npm run build
```

On PowerShell:

```powershell
$env:VITE_API_URL = "https://careergraph-ai-api-3f1w.onrender.com"
npm run build
```

Publish `frontend/dist/` from a static host with a single-page-app fallback to `index.html`.
`frontend/vercel.json` defines the Vite build, SPA rewrite and security headers used by the live
deployment. For a same-origin reverse proxy, leave `VITE_API_URL` unset so the frontend calls
`/api/...` and configure the proxy to forward that prefix to the API.

## Render and Vercel

The repository includes `render.yaml` for the backend and `frontend/vercel.json` for the frontend.

Render service `careergraph-ai-api`:

- native Python, free plan, Singapore, root directory `backend`, branch `main`, auto-deploy on;
- build `pip install -r requirements.txt`;
- start `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`;
- health check `/health`;
- environment: `ENVIRONMENT=production`, `DEBUG=False`, generated `SECRET_KEY`, pooled
  `DATABASE_URL`, unpooled `DATABASE_URL_UNPOOLED`, exact JSON `CORS_ORIGINS`,
  `GRAPH_BACKEND=memory`, `TRUST_PROXY_HEADERS=false`.

The start command applies migrations before serving traffic. A migration failure fails the deploy
instead of starting an incompatible process. Back up the database and run `alembic check` before
merging schema changes, and keep the pooled/unpooled pair on the same database.

Vercel project:

- Root Directory automatic while deploying from `frontend/` with the CLI; set it to `frontend` only
  if Git integration needs the repository root as the upload root;
- framework Vite;
- install `npm ci`, build `npm run build`, output `dist`;
- `VITE_API_URL` set to the Render origin only (no `/api`);
- SPA rewrite to `index.html` and the headers in `frontend/vercel.json`.

The current Vercel site was produced by the CLI because Git auto-connect failed. Until the Vercel
GitHub integration is connected, redeploy the frontend explicitly after frontend changes. Do not
commit `.vercel/`, `.env.local` or any token file; the frontend `.gitignore` covers them.

## Container images

The repository includes `backend/Dockerfile`, `frontend/Dockerfile` and `frontend/nginx.conf`.
Both images build without embedding secrets:

```bash
docker build -t careergraph-backend ./backend
docker build -t careergraph-frontend ./frontend
```

The frontend image serves the static bundle and proxies `/api/` to `http://backend:8000/`,
stripping the prefix exactly as the Vite development proxy does. Create a shared network and
provide production settings through a secret-managed environment file:

```bash
docker network create careergraph

# One-off migration release step, using a backed-up target database.
docker run --rm --network careergraph --env-file /secure/path/backend.env \
  careergraph-backend alembic upgrade head

docker run -d --name backend --network careergraph \
  --env-file /secure/path/backend.env \
  -v careergraph_uploads:/app/uploads \
  careergraph-backend

docker run -d --name frontend --network careergraph -p 8080:80 \
  careergraph-frontend
```

Terminate TLS at a load balancer or reverse proxy in front of the frontend container. Put
`/secure/path/backend.env` outside the repository and never pass secrets as build arguments.
`ENVIRONMENT=production` requires an `https://` CORS origin, so a plain-HTTP container smoke test
will fail validation by design; test production settings behind the real TLS origin.

These container definitions were prepared but **not executed in the release environment** because
Docker was unavailable there. Validate the images and network path in staging before relying on
them. In particular, confirm:

- the migration step completes and `alembic check` is clean;
- `/health` responds through the frontend's `/api/health` proxy;
- login, resume upload and the advisor work with the real origin and CORS settings;
- uploaded resume data is stored in the `careergraph_uploads` volume and included in backups;
- the container runs as the unprivileged `careergraph` user;
- outbound HTTPS to `jobicy.com` is allowed if live opportunity search is enabled, and the
  provider's attribution/link-back requirements are preserved;
- the read-only MCP stdio process is **not** started or exposed by the container.

## Database migrations

- Alembic is the schema history; startup table creation is a development convenience, not a
  replacement for migrations.
- Runtime uses `DATABASE_URL` (pooled). Alembic uses `DATABASE_URL_UNPOOLED` only when it is
  recognizably the direct endpoint for the same application database; otherwise it falls back to
  the application URL rather than silently migrating a different database.
- Take a backup and verify the target database before running `alembic upgrade head`.
- Run `alembic check` so a migration/model mismatch fails the release instead of reaching users.
- Migrations are additive in the verified history. Review any future downgrade plan carefully;
  do not treat downgrades as a routine rollback for data-bearing systems.
- SQLite is suitable for local development, not a shared production store.
- PostgreSQL 16 migrations and round-trip tests passed in the CI integration job against a
  disposable service container.

## Neo4j

- The default `GRAPH_BACKEND=memory` requires no graph server.
- For a shared graph, use Neo4j 5 and a dedicated account/password.
- Restrict network access to the Bolt port; do not expose the browser UI publicly.
- If the adapter cannot connect, the app falls back to the in-memory graph. That keeps the service
  available but means graph persistence is not active; monitor the backend logs and graph status.
- Live Neo4j tests are opt-in and use a disposable graph. Never run their write-enabled setup
  against production.

## Optional LLM provider

The advisor works without a key. If you enable OpenRouter:

- keep the key backend-only;
- add provider spend limits, alarms and a kill switch at the gateway, because there is no
  application-level per-user LLM quota (only a coarse in-process rate-limit bucket);
- monitor provider failures, timeouts and validation fallbacks;
- keep the deterministic fallback enabled;
- confirm that provider data handling is acceptable for the deployment's privacy policy.

A live OpenRouter call has not been verified in this repository because no provider key was
available. Unit tests exercise the request/validation/fallback behavior with a fake client.

## Live opportunity provider

`GET /career/opportunities` makes an outbound HTTPS request to Jobicy's public API on a cache miss.
The response is cached in process for ten minutes and listing links are restricted to Jobicy. If the
provider is unavailable, the API returns HTTP 200 with `available=false` and a notice instead of
inventing listings. Allow egress to `jobicy.com` and review the provider's terms and attribution
requirements before enabling the feature in production. For an internal-only deployment, block the
host at the network layer; the endpoint then reports the unavailable state.

## Read-only MCP server

`python -m app.mcp_server` is a local stdio integration for developer tools. Do not start it as a
network service or expose stdin/stdout through a proxy without adding authentication and
authorization. See [MCP](MCP.md). The API container does not run it.

## Health and monitoring

- `GET /health` is the application/database health endpoint.
- `GET /docs` is the interactive API documentation when exposed; protect it if necessary.
- Monitor:
  - HTTP 5xx rates and latency;
  - database connectivity and connection-pool saturation;
  - GitHub `503`/rate-limit responses;
  - Neo4j fallback warnings when the graph backend is configured;
  - LLM provider errors, validation fallbacks and spend;
  - resume upload failures and storage capacity.

The application has no metrics backend, tracing exporter or alerting integration. Add those at the
platform layer.

## Backups and recovery

Back up:

- the relational database (PostgreSQL dump or SQLite file as appropriate);
- uploaded resume files in `backend/uploads/` or the configured production storage;
- Neo4j data if the graph backend is used;
- deployment secrets and configuration in the secret manager.

Test a restore into a disposable environment before relying on a backup. The repository does not
include a backup job or restore automation.

## Rollback

Use the hosting platform's previous release artifact and keep the database backup from before the
migration. Because migrations may be forward-only in practice, do not assume that redeploying old
application code is sufficient; check schema compatibility and restore from backup if required.

## Docker Compose

`docker-compose.yml` defines development PostgreSQL 16 and Neo4j containers. The release
environment did not have Docker available, so the Compose file was not executed as part of the
release. The live-service verification path was the GitHub Actions `integration` job's disposable
service containers. If you use Compose:

- treat the sample passwords as development-only;
- run migrations after the containers are healthy;
- never expose the database ports to the public internet;
- do not run destructive Neo4j integration setup against a graph you care about.

## Release checklist

1. Back up the target database and files; record `alembic current`.
2. Set production secrets and exact CORS origins; keep `DEBUG=False`.
3. Set explicit `RATE_LIMIT_*` values for the expected traffic and configure
   `TRUST_PROXY_HEADERS`/`TRUSTED_PROXY_IPS` only if a known proxy fronts the API.
4. Apply migrations and run `alembic check`.
5. Run backend tests, frontend lint/tests/build and `pip check`.
6. Build the frontend with `VITE_API_URL` set to the API origin (or deploy the same-origin `/api`
   proxy variant) and publish `dist` with the SPA fallback and security headers.
7. Confirm `/health` reports `database: connected`, the exact-origin CORS preflight succeeds, and
   registration, login, profile update, resume upload, gap analysis, roadmap progress, assessments,
   learning resources, mentorship, opportunities and the advisor work from the deployed URL.
8. Confirm the frontend bundle references the intended API origin and does not contain a token or
   secret.
9. If the LLM provider is enabled, verify a live explanation and its citations without exposing
   the key; otherwise confirm the deterministic fallback identifies that no key is configured.
10. Confirm logs do not contain tokens, passwords, resume text or provider keys.
11. Review [SECURITY.md](SECURITY.md) and complete the deployment hardening checklist.

## Related documentation

- [Development](DEVELOPMENT.md)
- [Testing](TESTING.md)
- [Security](SECURITY.md)
- [Architecture](ARCHITECTURE.md)
