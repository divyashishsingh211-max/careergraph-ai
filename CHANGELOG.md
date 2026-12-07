# Changelog

This project does not yet have a tagged release or a package published to a registry. The dates
below describe repository milestones from the Git history; they are not release dates for a hosted
service.

## Unreleased

### Demonstration-ready redesign and seeded workspace

- Added a grouped authenticated sidebar shell with active-route marking, a focus-trapped mobile
  drawer, inert background content, Escape/backdrop dismissal and focus restoration.
- Rebuilt the student dashboard as a data-driven command center with readiness, target career,
  evidence metrics, roadmap, assessment, mentorship and advisor panels. Failed widgets render as
  explicit errors, never as fabricated zeros.
- Refreshed the design tokens, typography, public pages and every authenticated page; fixed two
  WCAG AA contrast issues found by axe-core.
- Added 9 app-shell tests. The current suite records 83 frontend tests across 13 files.
- Logout now names the sign-in page as its destination instead of racing the protected-route guard,
  which had made the post-logout URL depend on render ordering.
- Seeded the hosted Neon production branch after a reviewed dry-run and explicit owner approval:
  10 students, 5 alumni, 15 profiles, 10 assessments, 10 roadmaps and 6 mentorships, with existing
  non-demo accounts preserved. Credentials remain local and gitignored.
- Live-verified the deployed frontend and API against all 15 seeded accounts with no functional,
  console, network or layout failures: dashboards, role-specific routes, a cited advisor answer,
  mobile drawer, reload persistence and logout.
- Updated the README, demonstration runbook, deployment and testing documentation, plus fresh
  screenshots of the redesigned interface captured from that deployment.

### Occupation intelligence, learning guidance and hardening

- Added production configuration validation, public-profile privacy boundaries, upload magic-byte
  checks and sanitized parser errors.
- Added an in-process rate limiter and baseline security headers, with explicit multi-worker/proxy
  limitations documented.
- Added attributed ESCO 1.2.1 and O*NET 31.0 subsets with reproducible `--check` importers.
- Added transparent O*NET occupation recommendations with per-result evidence and an offline
  retrieval evaluation.
- Added 43 curated learning-resource profiles, roadmap study links/practice projects and
  assessment weak-skill guidance.
- Added cached, attributed Jobicy remote-listing search with deterministic skill-overlap ordering
  and honest provider-failure states.
- Added a local, read-only stdio MCP server over curated data.
- Added frontend opportunity search and roadmap study links while preserving the existing design.
- Verified 436 backend tests passed with 7 opt-in skips, 83 frontend tests passed, lint/build clean,
  dataset checks and `alembic check` clean, and a live local HTTP smoke flow successful.

### Documentation and repository polish

- Rebuilt the root README as a project landing page with real application screenshots, an
  architecture overview, verified setup commands, configuration reference and honest limitations.
- Added architecture, development, testing, security, deployment and API documentation.
- Added an editable architecture diagram, README banner and GitHub social-preview image under
  `docs/assets/`.
- Added issue-report and pull-request templates, `.editorconfig`, `.gitattributes` and repository
  hygiene notes.
- Documented that no license is currently declared and that a licensing decision belongs to the
  repository owner.
- Did not change application behavior, database models or migrations.

## 2026-10-27

### Verified release candidate

- Added the Phase 7 Grounded Career Advisor: local BM25 retrieval, curated source attribution,
  citation/link validation, optional OpenRouter explanations and deterministic extractive fallback.
- Added advisor frontend states, protected routing, dashboard/gap/roadmap entry points and
  responsive styling.
- Hardened resume-review provenance preservation and GitHub/assessment evidence handling.
- Added opt-in live PostgreSQL and Neo4j tests and hardened Neo4j lifecycle/fallback behavior.
- Recorded successful live PostgreSQL 16 and Neo4j 5.24 integration in GitHub Actions.
- Verified 334 backend tests passed with 7 skips, 60 frontend tests passed, lint clean and
  production build successful.

## 2026-10-21

### Evidence and verification UI

- Added GitHub verification with deterministic public-repository analysis, fork exclusion and
  evidence-only skill confirmation.
- Added LinkedIn URL storage with explicit unverified/self-declared semantics.
- Added verification UI and dashboard integration.

## 2026-10-18

### Assessments and mentorship

- Added the curated assessment bank, deterministic grading, per-step review and evidence-only
  skill confirmation.
- Added alumni matching with itemized factor scoring and a party-scoped mentorship request
  lifecycle.
- Added assessment and mentor screens, tests and documentation.

## 2026-10-17

### Skill gaps, graph and roadmaps

- Added the occupation catalog, deterministic weighted readiness scoring and gap explanations.
- Added the curated skill-dependency graph with in-memory and optional Neo4j adapters.
- Added prerequisite-ordered roadmaps, persisted progress and refresh semantics.
- Added the React dashboard, profile, resume, gap and roadmap screens; expanded the Vitest suite and
  CI.

## 2026-10-14

### Foundation

- Initial FastAPI/React foundation with JWT authentication, profiles, health checks, SQLite
  development setup, resume intelligence and project documentation.

## Related documents

- [README](README.md)
- [Release verification](docs/TESTING.md)
- [Architecture](docs/ARCHITECTURE.md)
