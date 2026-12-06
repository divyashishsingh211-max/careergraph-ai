"""Tests for live opportunity discovery, attribution and graceful fallback."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy import select

from app.models.user import User
from app.schemas.opportunities import OpportunitySearchResponse
from app.services import opportunity_service


def _provider_payload() -> dict:
    return {
        "success": True,
        "jobCount": 2,
        "lastUpdate": "2026-12-06T05:34:44+00:00",
        "jobs": [
            {
                "id": 101,
                "url": "https://jobicy.com/jobs/101-junior-python-developer",
                "jobTitle": "Junior Python Developer",
                "companyName": "Example Remote Ltd",
                "jobGeo": "APAC",
                "jobType": ["Full-Time"],
                "jobLevel": "Junior",
                "jobIndustry": ["Software Engineering"],
                "jobExcerpt": "Build APIs with Python and SQL.",
                "jobDescription": "<p>Python, SQL and Docker.</p><script>ignore me</script>",
                "pubDate": "2026-12-05T10:00:00+00:00",
                "expiryDate": None,
                "salaryMin": 12000,
                "salaryMax": 18000,
                "salaryCurrency": "USD",
                "salaryPeriod": "yearly",
            },
            {
                "id": 102,
                "url": "https://jobicy.com/jobs/102-data-analyst",
                "jobTitle": "Data Analyst",
                "companyName": "Analytics Co",
                "jobGeo": "Anywhere",
                "jobType": ["Contract"],
                "jobLevel": "Midweight",
                "jobIndustry": ["Data Science & Analytics"],
                "jobExcerpt": "Analyse product data.",
                "jobDescription": "<p>SQL and Python reporting.</p>",
                "pubDate": "2026-12-04T10:00:00+00:00",
                "expiryDate": "2027-01-04T00:00:00+00:00",
                "salaryMin": None,
                "salaryMax": None,
                "salaryCurrency": None,
                "salaryPeriod": None,
            },
        ],
    }


def _mock_client(payload: dict | None = None, *, status_code: int = 200, error: Exception | None = None):
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if error is not None:
            raise error
        return httpx.Response(status_code, json=payload or {}, request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return client, calls


def _set_profile_skills(client, headers, skills):
    response = client.put(
        "/profile/student",
        json={"skills": [{"name": name, "level": "intermediate"} for name in skills]},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture(autouse=True)
def _clear_opportunity_cache():
    opportunity_service.clear_cache()
    yield
    opportunity_service.clear_cache()


def test_service_normalizes_listings_and_explains_skill_overlap(
    client, make_user, db_session
):
    headers, payload = make_user(email="opp-student@example.com")
    _set_profile_skills(client, headers, ["Python", "SQL"])
    user = db_session.execute(
        select(User).where(User.id == payload["user_id"])
    ).scalar_one()

    provider, _calls = _mock_client(_provider_payload())
    result = opportunity_service.search_opportunities(
        db_session, user, query="python", limit=2, client=provider
    )

    assert isinstance(result, OpportunitySearchResponse)
    assert result.available is True
    assert result.source == "Jobicy"
    assert "Jobicy" in result.attribution
    assert result.documentation_url == "https://jobi.cy/apidocs"
    assert result.returned_count == 2

    first = next(item for item in result.items if item.id == 101)
    assert first.title == "Junior Python Developer"
    assert first.company == "Example Remote Ltd"
    assert first.url.startswith("https://jobicy.com/")
    assert first.remote is True
    assert first.salary.minimum == 12000
    assert first.detected_skills == ["Python", "SQL", "Docker"]
    assert first.matched_skills == ["Python", "SQL"]
    assert first.missing_skills == ["Docker"]
    assert first.match_score == 67
    assert "Matches 2 of 3 detected skills" in first.match_explanation
    # The description is reduced to an excerpt; raw HTML/script contents are
    # not returned to the client.
    assert "<p>" not in first.excerpt
    assert "ignore me" not in first.excerpt


def test_service_ignores_malformed_provider_list_fields(
    client, make_user, db_session
):
    headers, payload = make_user(email="opp-malformed@example.com")
    user = db_session.execute(
        select(User).where(User.id == payload["user_id"])
    ).scalar_one()

    data = _provider_payload()
    data["jobs"][0]["jobType"] = "Full-Time"  # provider bug: string, not list
    data["jobs"][0]["jobIndustry"] = {"unexpected": "shape"}
    provider, _calls = _mock_client(data)
    result = opportunity_service.search_opportunities(
        db_session, user, limit=2, client=provider
    )

    first = next(item for item in result.items if item.id == 101)
    assert first.employment_types == []
    assert first.industries == []


def test_service_filters_non_jobicy_or_insecure_urls(client, make_user, db_session):
    headers, payload = make_user(email="opp-url@example.com")
    _set_profile_skills(client, headers, ["Python"])
    user = db_session.execute(
        select(User).where(User.id == payload["user_id"])
    ).scalar_one()

    data = _provider_payload()
    data["jobs"][0]["url"] = "http://jobicy.com/jobs/unsafe"
    data["jobs"][1]["url"] = "https://evil.example/jobs/102"
    provider, _calls = _mock_client(data)
    result = opportunity_service.search_opportunities(
        db_session, user, limit=2, client=provider
    )

    assert result.available is True
    assert result.returned_count == 0
    assert "No live remote listings matched" in (result.notice or "")


def test_service_caches_repeated_queries(client, make_user, db_session):
    headers, payload = make_user(email="opp-cache@example.com")
    user = db_session.execute(
        select(User).where(User.id == payload["user_id"])
    ).scalar_one()

    provider, calls = _mock_client(_provider_payload())
    first = opportunity_service.search_opportunities(
        db_session, user, query="python", limit=2, client=provider
    )
    second = opportunity_service.search_opportunities(
        db_session, user, query="python", limit=2, client=provider
    )

    assert first.cached is False
    assert second.cached is True
    assert calls["count"] == 1
    assert second.items[0].id == first.items[0].id


def test_service_serves_labelled_stale_cache_when_provider_fails(
    client, make_user, db_session, monkeypatch
):
    headers, payload = make_user(email="opp-stale@example.com")
    user = db_session.execute(
        select(User).where(User.id == payload["user_id"])
    ).scalar_one()

    provider, _calls = _mock_client(_provider_payload())
    opportunity_service.search_opportunities(
        db_session, user, query="python", limit=2, client=provider
    )

    # Make the cache entry stale but still within the fallback window.
    monkeypatch.setattr(opportunity_service, "CACHE_TTL_SECONDS", 0)
    failing, _calls = _mock_client(error=httpx.ConnectError("offline"))
    result = opportunity_service.search_opportunities(
        db_session, user, query="python", limit=2, client=failing
    )

    assert result.available is True
    assert result.stale is True
    assert result.cached is True
    assert result.returned_count > 0
    assert "cached listings" in (result.notice or "").lower()


def test_service_returns_unavailable_without_inventing_jobs(client, make_user, db_session):
    headers, payload = make_user(email="opp-down@example.com")
    user = db_session.execute(
        select(User).where(User.id == payload["user_id"])
    ).scalar_one()

    failing, _calls = _mock_client(error=httpx.TimeoutException("timeout"))
    result = opportunity_service.search_opportunities(
        db_session, user, query="python", limit=2, client=failing
    )

    assert result.available is False
    assert result.items == []
    assert result.returned_count == 0
    assert "temporarily unavailable" in (result.notice or "")
    assert result.attribution


def test_service_rejects_provider_error_payload(client, make_user, db_session):
    headers, payload = make_user(email="opp-error@example.com")
    user = db_session.execute(
        select(User).where(User.id == payload["user_id"])
    ).scalar_one()

    provider, _calls = _mock_client({"success": False, "error": "bad"})
    result = opportunity_service.search_opportunities(
        db_session, user, limit=2, client=provider
    )
    assert result.available is False
    assert result.items == []


def test_endpoint_requires_student_and_forwards_filters(client, make_user, monkeypatch):
    headers, _payload = make_user(email="opp-endpoint@example.com")

    captured = {}

    def fake_search(db, user, **kwargs):
        captured.update(kwargs)
        return OpportunitySearchResponse(
            available=True,
            fetched_at=datetime.now(timezone.utc),
            returned_count=1,
            items=[
                {
                    "id": 1,
                    "title": "Junior Developer",
                    "company": "Example",
                    "location": "APAC",
                    "url": "https://jobicy.com/jobs/1",
                    "employment_types": ["Internship"],
                    "match_score": 50,
                    "match_explanation": "Matches 1 of 2 detected skills.",
                }
            ],
        )

    monkeypatch.setattr("app.routes.career.search_opportunities", fake_search)
    response = client.get(
        "/career/opportunities",
        params={
            "query": "python",
            "geo": "apac",
            "level": "entry-level",
            "type": "internship",
            "limit": 5,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["items"][0]["source"] == "Jobicy"
    assert captured == {
        "query": "python",
        "geo": "apac",
        "industry": None,
        "level": "entry-level",
        "employment_type": "internship",
        "limit": 5,
    }

    alumni_headers, _ = make_user(email="opp-alumni@example.com", role="alumni")
    denied = client.get("/career/opportunities", headers=alumni_headers)
    assert denied.status_code == 403

    invalid = client.get(
        "/career/opportunities", params={"type": "permanent"}, headers=headers
    )
    assert invalid.status_code == 422
