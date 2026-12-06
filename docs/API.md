# API Reference

The FastAPI application serves routes at the backend root (`http://localhost:8000`). The React
client calls `/api/...`; in local development Vite rewrites `/api` to the backend. A deployed
reverse proxy must provide the same mapping.

Interactive OpenAPI documentation is available at `/docs` and `/openapi.json` while the API is
running.

## Authentication

- Protected routes require `Authorization: Bearer <JWT>`.
- Obtain a token with `POST /auth/login`.
- Tokens expire according to `ACCESS_TOKEN_EXPIRE_MINUTES` (24 hours by default).
- Missing, malformed or expired tokens return `401`.
- Role or ownership failures use `403` where the role is the problem and `404` where revealing
  another user's resource would leak its existence.

## System and authentication

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| GET | `/health` | Server and database health | No |
| POST | `/auth/register` | Create an account; the web UI exposes student/alumni roles | No |
| POST | `/auth/login` | Log in and receive a JWT | No |
| GET | `/auth/me` | Current user | Yes |

Public registration accepts only `student` and `alumni`. An `admin` role is rejected with `422`,
and the service layer independently refuses to create administrators through registration; see
[SECURITY.md](SECURITY.md).

## Profiles and mentors

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| GET | `/profile/me` | Current profile and completion score | Yes |
| PUT | `/profile/student` | Update student education, target role and skills | Student |
| PUT | `/profile/alumni` | Update alumni role, expertise and availability | Alumni |
| GET | `/profile/{user_id}` | Public profile with safe fields only | No |
| GET | `/alumni` | Available alumni mentors, optional `expertise` filter | No |

## Resume intelligence

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| POST | `/resume/upload` | Upload and parse PDF, DOCX or TXT (10 MB limit) | Student |
| GET | `/resume/latest` | Most recent parsed resume for the current user | Student |
| POST | `/resume/confirm-skills` | Confirm reviewed skills with `resume` or `self` provenance | Student |

Resume confirmation preserves assessment and GitHub evidence and does not accept those sources in
the request.

## Skill gaps and readiness

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| GET | `/career/occupations` | Curated occupation catalog | Yes |
| GET | `/career/occupations/{key}` | Occupation with required and optional skills | Yes |
| GET | `/career/gap-analysis` | Deterministic readiness analysis, optional `?occupation=` | Student |

Readiness is a weighted coverage metric, not a probability of employment.

## Occupation reference data and recommendations

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| GET | `/career/esco/metadata` | ESCO snapshot version, source and licence note | Yes |
| GET | `/career/esco/occupations` | ESCO occupation subset with real ESCO URIs and codes | Yes |
| GET | `/career/esco/occupations/{key}` | ESCO occupation with genuine essential/optional skill links | Yes |
| GET | `/career/recommendations` | Rank O*NET IT occupations against the current student's evidence | Student |
| GET | `/career/opportunities` | Live remote listings from Jobicy with skill-overlap evidence; filters: `query`, `geo`, `industry`, `level`, `type`, `limit` | Student |
| GET | `/career/learning-resources` | Skills with curated study material | Student |
| GET | `/career/learning-resources/{slug}` | Curated resources, practice projects and prerequisites for one skill | Student |

`/career/recommendations` accepts `limit` from 1 to 20. It uses the authenticated student's latest
resume text (never returned or logged), confirmed profile skills and target role. Ranking is a
deterministic TF-IDF cosine similarity over real O*NET 31.0 titles, reported titles, descriptions,
tasks and software-skill examples. The response includes matched terms or software evidence,
O*NET-SOC codes and attribution.

Similarity is bounded in `[0, 1]` and measures **lexical overlap only**. It is not a trained model,
a probability of employment or a qualification judgement. If there is not enough readable input,
the endpoint returns `400` instead of inventing results. Each result includes a human-readable
`evidence_summary` derived from shared terms and O*NET software examples.

`/career/opportunities` queries Jobicy's public remote-jobs API. Results are cached in process for
ten minutes, always carry the Jobicy source/attribution and link to the original listing, and return
an unavailable/empty payload (HTTP 200) when the provider cannot be reached. `match_score` is the
share of detected listing skills already on the student's profile; it is an ordering heuristic, not
a hiring probability. A stale cache may be served with `stale=true` and an explicit notice.

`/career/learning-resources/{slug}` returns links from official documentation or named free
providers plus self-directed practice projects. Links are not automatically availability-checked;
completing a resource does not grant a certificate or prove competence.

The checked-in snapshots are subsets, not the complete datasets:

- ESCO 1.2.1 — European Commission reference data, with genuine ESCO occupation and skill URIs.
- O*NET 31.0 — U.S. Department of Labor, Employment and Training Administration, used under
  CC BY 4.0. CareerGraph AI reorganised a subset of the source data.

The import scripts under [`backend/scripts/`](../backend/scripts/) support reproducible refreshes
and offline `--check` validation. Imported records remain separate from the curated readiness
catalog and are never relabelled as curated data.

## Skill dependency graph

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| GET | `/graph/stats` | Active backend, node/edge counts and acyclicity | Yes |
| GET | `/graph/skills/{skill}` | Transitive prerequisites and direct dependents | Yes |

## Learning roadmap

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| POST | `/roadmap/generate` | Generate a prerequisite-ordered roadmap | Student |
| GET | `/roadmap` | Current active roadmap | Student |
| GET | `/roadmap/{roadmap_id}` | A roadmap owned by the current user | Student |
| GET | `/roadmap/{roadmap_id}/explanations` | Per-step explanations | Student |
| POST | `/roadmap/{roadmap_id}/steps` | Update one step's progress | Student |
| POST | `/roadmap/refresh` | Regenerate from current skills and target role | Student |

Roadmap endpoints are ownership-scoped. Requesting another user's roadmap returns `404`. Each step
includes `preferred_resource`, `learning_resources` and `practice_projects` from the curated
learning catalog; these are study suggestions, not certificates or proof of competence.

## Skill assessments

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| GET | `/assessments` | Curated assessment catalogue | Student |
| GET | `/assessments/attempts` | Attempt history, newest first | Student |
| GET | `/assessments/{key}` | One assessment's questions; answers are not included | Student |
| POST | `/assessments/{key}/start` | Start an attempt and return questions | Student |
| POST | `/assessments/attempts/{id}/submit` | Grade an attempt deterministically | Student |
| POST | `/assessments/attempts/{id}/confirm-skills` | Add skills passed in that attempt | Student |

A pass suggests evidence; the student confirms what is added. It is not a certification. Grading
returns `weak_skills` (per-skill score and pass state) and `recommended_next_steps` that point to
the learning-resource catalog. Attempt history exposes the same weak-skill evidence.

## Alumni matching and mentorship

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| GET | `/mentorship/matches` | Rank available alumni for the current student | Student |
| GET | `/mentorship/requests` | Sent requests (student) or received requests (alumni) | Yes |
| POST | `/mentorship/requests` | Request mentorship | Student |
| POST | `/mentorship/requests/{id}/accept` | Accept a request (targeted mentor; capacity enforced) | Alumni |
| POST | `/mentorship/requests/{id}/decline` | Decline a request (targeted mentor) | Alumni |
| POST | `/mentorship/requests/{id}/cancel` | Cancel your own pending request | Student |

Request actions are party-scoped. A non-party gets `404`; a party without the required role gets
`403`.

## GitHub and LinkedIn verification

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| POST | `/verification/github` | Fetch a public GitHub account and repositories; store analysis | Student |
| GET | `/verification/github` | Stored verification, `404` if none | Student |
| DELETE | `/verification/github` | Unlink account; GitHub-sourced skills become self-reported | Student |
| POST | `/verification/github/confirm-skills` | Add selected detected skills | Student |
| POST | `/verification/linkedin` | Save a LinkedIn URL as self-declared, unverified | Student |
| GET | `/verification/linkedin` | Stored LinkedIn link, `404` if none | Student |
| GET | `/verification/status` | Combined GitHub and LinkedIn status | Student |

GitHub uses the public, unauthenticated REST API. Upstream failures map to `404` for an unknown
account, `503` for rate limits/network failures and `502` for other upstream errors. LinkedIn is
always `verified: false`.

## Grounded career intelligence

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| POST | `/intelligence/ask` | Ask a career-learning question; return answer, mode, sources, context, privacy note and limitations | Student/Admin |
| GET | `/intelligence/status` | Retrieval, LLM and corpus status without exposing the key | Yes |

`occupation` is optional and defaults to the student's saved target role. An explicitly requested
unknown occupation returns `404`; a stale role on the profile is treated as no target role. The
route does not accept a user ID, resume payload or arbitrary prompt context.

The response's `llm_used` is exactly `mode == "llm"`. When no key is configured, the backend uses
`grounded_extractive` and still returns cited source cards. When a model response fails citation or
link validation, the same deterministic fallback is used with an explicit notice.

## Read-only MCP server

The API does not expose an MCP endpoint. The repository includes a separate local stdio MCP
process with read-only tools over the curated datasets:

```bash
cd backend
python -m app.mcp_server
```

It has no database, user-account or write access. Protocol subset, tools and security boundaries
are documented in [MCP](MCP.md).

## Error handling

- FastAPI validation errors return `422` with field details.
- API errors use a string or structured `detail`; the frontend's `formatApiError` normalizes both.
- The API never reports a successful verification or LLM answer that did not actually pass its
  checks.
