"""Tests for curated learning resources, roadmap exposure and study guidance."""

from __future__ import annotations

from urllib.parse import urlparse

import pytest

from app.data.learning_resources import (
    LEARNING_RESOURCES,
    direct_prerequisites,
    get_learning_profile_by_slug,
    get_learning_skill_by_slug,
    skill_slug,
    supported_skills,
)
from app.data.occupations import get_occupation, list_occupations
from app.data.skills_taxonomy import TAXONOMY


def _required_skills():
    required = set()
    for summary in list_occupations():
        occupation = get_occupation(summary["key"])
        required.update(skill["name"] for skill in occupation["required_skills"])
    return required


def test_every_skill_required_by_a_curated_occupation_has_learning_resources():
    missing = sorted(_required_skills() - set(LEARNING_RESOURCES))
    assert missing == [], f"occupations require skills without resources: {missing}"


def test_learning_resources_only_reference_canonical_taxonomy_skills():
    unknown = sorted(set(LEARNING_RESOURCES) - set(TAXONOMY))
    assert unknown == []


def test_resource_links_are_https_and_provider_details_are_complete():
    for skill, profile in LEARNING_RESOURCES.items():
        assert profile["description"].strip(), skill
        assert profile["resources"], skill
        assert profile["projects"], skill
        for resource in profile["resources"]:
            parsed = urlparse(resource["url"])
            assert parsed.scheme == "https", resource["url"]
            assert parsed.hostname, resource["url"]
            assert resource["provider"].strip()
            assert resource["level"] in {"beginner", "intermediate", "advanced"}
            assert isinstance(resource["official"], bool)
            assert isinstance(resource["free"], bool)


def test_slugs_are_unique_and_resolve_back_to_the_same_skill():
    slugs = [skill_slug(name) for name in LEARNING_RESOURCES]
    assert len(slugs) == len(set(slugs))
    for skill, slug in zip(LEARNING_RESOURCES, slugs):
        assert get_learning_skill_by_slug(slug) == skill
        assert get_learning_profile_by_slug(slug) is LEARNING_RESOURCES[skill]


def test_unknown_slug_is_not_invented():
    assert get_learning_profile_by_slug("not-a-real-skill") is None
    assert get_learning_skill_by_slug("not-a-real-skill") is None


def test_prerequisites_are_read_from_the_curated_graph():
    assert "JavaScript" in direct_prerequisites("React")
    assert direct_prerequisites("Python") == []


def test_catalog_requires_authentication(client):
    assert client.get("/career/learning-resources").status_code == 401


def test_catalog_lists_supported_skills(client, make_user):
    headers, _ = make_user(email="learning-catalog@example.com")
    response = client.get("/career/learning-resources", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == "curated"
    assert body["supported_skill_count"] == len(LEARNING_RESOURCES)
    assert len(body["entries"]) == len(LEARNING_RESOURCES)
    by_skill = {entry["skill"]: entry for entry in body["entries"]}
    assert by_skill["Python"]["slug"] == "python"
    assert by_skill["Python"]["category"] == TAXONOMY["Python"]["category"]
    assert by_skill["Python"]["has_official_resource"] is True
    assert by_skill["Python"]["resource_count"] >= 1
    assert "certificate data is invented" in body["note"]


def test_detail_returns_curated_resources_and_projects(client, make_user):
    headers, _ = make_user(email="learning-detail@example.com")
    response = client.get("/career/learning-resources/shell-bash", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["skill"] == "Shell / Bash"
    assert body["slug"] == "shell-bash"
    assert body["category"] == TAXONOMY["Shell / Bash"]["category"]
    assert body["resources"]
    assert body["practice_projects"]
    assert body["preferred_resource"]["official"] is True
    assert body["preferred_resource"]["free"] is True
    assert body["preferred_resource"]["url"].startswith("https://")
    assert body["note"]

    react = client.get("/career/learning-resources/react", headers=headers)
    assert react.status_code == 200
    assert "JavaScript" in react.json()["prerequisites"]


def test_unknown_skill_slug_is_404(client, make_user):
    headers, _ = make_user(email="learning-404@example.com")
    response = client.get("/career/learning-resources/astronaut", headers=headers)
    assert response.status_code == 404
    assert "No curated learning resources" in response.json()["detail"]


def test_alumni_cannot_use_student_learning_endpoints(client, make_user):
    headers, _ = make_user(email="learning-alumni@example.com", role="alumni")
    assert client.get("/career/learning-resources", headers=headers).status_code == 403


def test_roadmap_steps_expose_preferred_resources_and_projects(client, make_user):
    headers, _ = make_user(email="learning-roadmap@example.com")
    created = client.post(
        "/roadmap/generate",
        json={"occupation": "Frontend Developer"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    steps = created.json()["steps"]
    assert steps
    for step in steps:
        assert step["preferred_resource"] is not None, step["skill"]
        assert step["preferred_resource"]["url"].startswith("https://")
        assert step["learning_resources"]
        assert step["practice_projects"]

    # Updating progress returns the same study material, not a stripped step.
    first = steps[0]
    updated = client.post(
        f"/roadmap/{created.json()['id']}/steps",
        json={"skill": first["skill"], "state": "in_progress"},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["step"]["preferred_resource"]["url"].startswith("https://")


def test_assessment_exposes_weak_skills_and_study_steps(client, make_user):
    headers, _ = make_user(email="learning-assessment@example.com")
    started = client.post(
        "/assessments/python-fundamentals/start", headers=headers
    )
    assert started.status_code == 201, started.text
    attempt_id = started.json()["attempt"]["id"]

    # No answers: every question is incorrect, so every skill is a weak area.
    submitted = client.post(
        f"/assessments/attempts/{attempt_id}/submit",
        json={"answers": []},
        headers=headers,
    )
    assert submitted.status_code == 200, submitted.text
    body = submitted.json()
    assert body["suggested_skills"] == []
    weak = {skill["skill"]: skill for skill in body["weak_skills"]}
    assert weak["Python"]["score_percent"] == 0
    assert weak["Python"]["passed"] is False
    assert body["recommended_next_steps"]
    assert any("Python" in step for step in body["recommended_next_steps"])
    assert "learning-resources" in body["recommended_next_steps"][-1]

    # The attempt history exposes the same weak areas.
    history = client.get("/assessments/attempts", headers=headers)
    assert history.status_code == 200
    assert history.json()[0]["weak_skills"]
