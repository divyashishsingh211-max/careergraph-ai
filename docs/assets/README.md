# Documentation Assets

These files are used by the README and docs. Everything here is repository-local; no external
image host is required.

| File | Purpose | Provenance |
| --- | --- | --- |
| `readme-banner.svg` | README visual header | Original SVG created for this repository |
| `architecture.svg` | System architecture diagram | Original SVG based on the implemented components |
| `github-social-preview.svg` | Editable source for the social preview | Original SVG created for this repository |
| `github-social-preview.png` | GitHub repository social preview (1280x640) | Rendered locally from the SVG |
| `screenshots/dashboard.png` | Dashboard command center | Deployed app, synthetic demo data |
| `screenshots/assessments.png` | Assessment history and feedback | Deployed app, synthetic demo data |
| `screenshots/career-gap.png` | Skill gaps and readiness | Deployed app, synthetic demo data |
| `screenshots/roadmap.png` | Learning roadmap | Deployed app, synthetic demo data |
| `screenshots/advisor.png` | Grounded advisor with cited sources | Deployed app, synthetic demo data |
| `screenshots/advisor-mobile.png` | Advisor at 390px | Deployed app, synthetic demo data |

## Screenshots

Screenshots were captured on 2026-12-07 from the deployed Vercel frontend (app commit `e6e0b49`)
against the hosted API and its seeded synthetic demo accounts. The demo people, profiles and companies are synthetic. No real
user records, session cookies, tokens, passwords or private resumes are shown. The deployment is a
demonstration; the screenshots do not imply production support or uptime.

## Social preview

GitHub does not read a social-preview image from the repository automatically. A repository owner
with settings permission must upload `github-social-preview.png` under
**Settings -> General -> Social preview**. The image is decorative and is not an application
screenshot.

## Diagram editing

The SVG files are self-contained: they use installed/system fonts, gradients, filters and shapes,
but no remote fonts, scripts or network requests. Keep labels readable at normal GitHub display
width when editing. The architecture diagram must remain aligned with the actual fallback paths in
`backend/app/services/career_intelligence_service.py`.
