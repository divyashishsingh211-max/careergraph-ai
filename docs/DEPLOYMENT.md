# Deployment

CareerGraph AI has no hosted production deployment at the time of this revision. The repository
contains a working local application, a CI-verified backend/frontend, and live-service integration
tests. This guide describes a supported deployment shape and the checks that must be completed by
the operator.

## Supported architecture

```text
Browser
  -> static HTTPS site (React dist/)
  -> /api/* reverse proxy
  -> FastAPI process
       -> PostgreSQL
       -> optional Neo4j
       -> optional OpenRouter
       -> local curated corpus (inside the image)
```

The frontend requests `/api/...`. In local development Vite rewrites `/api` to
`http://localhost:8000`; in a deployed environment the reverse proxy must forward `/api` to the API
and preserve the rest of the path. Do not expose the Vite development server.

## Environment

Set these values in the server environment or a managed secret store. See
[`.env.example`](../.env.example) and [DEVELOPMENT.md](DEVELOPMENT.md) for the full reference.

Required for a shared deployment:

- a strong `SECRET_KEY`;
- the production `DATABASE_URL`;
- exact `CORS_ORIGINS` for the frontend origin;
- `DEBUG=False` and `ENVIRONMENT=production`.

Optional:

- `GRAPH_BACKEND=neo4j` plus `NEO4J_URI`, `NEO4J_USER` and `NEO4J_PASSWORD`;
- `OPENROUTER_API_KEY` for explanations that use the validated optional LLM path;
- provider tuning variables such as `LLM_MODEL`, `LLM_TIMEOUT_SECONDS`, `RAG_TOP_K` and
  `RAG_MIN_SCORE`;
- rate-limit tuning: `RATE_LIMIT_ENABLED`, the `RATE_LIMIT_*_LIMIT` /
  `RATE_LIMIT_*_WINDOW_SECONDS` pairs, `TRUST_PROXY_HEADERS` and `TRUSTED_PROXY_IPS`.

Do not put any of these in frontend source or a public build-time environment file.

## Rate limiting and proxy headers

The API has an in-process sliding-window limiter (authentication, uploads, advisor, writes and the
general API). It returns `429` with `Retry-After`. The state is per process and is lost on restart,
so a multi-worker or multi-replica deployment must also enforce shared limits at the reverse proxy.

If a trusted reverse proxy sets `X-Forwarded-For`, enable `TRUST_PROXY_HEADERS=true` and list only
that proxy's addresses/CIDRs in `TRUSTED_PROXY_IPS`. The app walks the forwarded chain from right to
left and uses the nearest untrusted hop, so client-supplied left-most entries are ignored. Do not
enable proxy trust when clients can reach the API directly, because they could forge their
rate-limit key. The nginx configuration forwards the original client address.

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

From `frontend/`:

```bash
npm ci
npm run build
```

Publish `frontend/dist/` from a static host or web server, with a single-page-app fallback to
`index.html`. Configure the same origin's `/api` proxy to the FastAPI service.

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
6. Build the frontend and deploy the static artifact with the `/api` proxy.
7. Confirm `/health`, a login, a profile update, a gap analysis, a learning-resource request, a
   live opportunity search and an advisor request in a staging environment.
8. If the provider is enabled, verify a live advisor explanation and its citations without
   exposing the key.
9. Confirm logs do not contain tokens, passwords, resume text or provider keys.
10. Review [SECURITY.md](SECURITY.md) and complete the deployment hardening checklist.

## Related documentation

- [Development](DEVELOPMENT.md)
- [Testing](TESTING.md)
- [Security](SECURITY.md)
- [Architecture](ARCHITECTURE.md)
