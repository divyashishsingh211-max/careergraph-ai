"""Regression tests for public profile data minimisation."""

import json


def _contains_key(value, key: str) -> bool:
    if isinstance(value, dict):
        return key in value or any(_contains_key(v, key) for v in value.values())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False


def test_public_student_profile_hides_private_fields(client, make_user):
    headers, payload = make_user(email="privacy_student@example.com")
    assert client.put(
        "/profile/student",
        headers=headers,
        json={
            "college": "Example Institute",
            "degree": "B.Tech CSE",
            "current_year": 3,
            "graduation_year": 2027,
            "cgpa": 8.7,
            "target_role": "Backend Developer",
            "bio": "Backend learner",
            "github_username": "example-student",
            "linkedin_url": "https://linkedin.com/in/example-student",
            "portfolio_url": "https://example-student.dev",
            "skills": [{"name": "Python", "level": "intermediate"}],
        },
    ).status_code == 200

    res = client.get(f"/profile/{payload['user_id']}")
    assert res.status_code == 200
    body = res.json()

    assert body["user_id"] == payload["user_id"]
    assert body["full_name"] == payload["full_name"]
    assert body["student_profile"]["target_role"] == "Backend Developer"
    assert body["student_profile"]["skills"][0]["name"] == "Python"

    # Account email, internal row IDs and private academic fields stay private.
    assert "email" not in json.dumps(body)
    assert "id" not in body
    assert "created_at" not in body
    assert "id" not in body["student_profile"]
    assert "user_id" not in body["student_profile"]
    assert "cgpa" not in body["student_profile"]
    assert "current_year" not in body["student_profile"]


def test_public_alumni_profile_and_directory_hide_email(client, make_user):
    headers, payload = make_user(
        email="privacy_alumni@example.com",
        role="alumni",
        full_name="Privacy Mentor",
    )
    assert client.put(
        "/profile/alumni",
        headers=headers,
        json={
            "company": "Example Corp",
            "job_title": "Staff Engineer",
            "years_of_experience": 8,
            "college": "Example Institute",
            "graduation_year": 2018,
            "expertise_areas": ["System Design"],
            "bio": "Mentoring backend engineers",
            "linkedin_url": "https://linkedin.com/in/privacy-mentor",
            "github_username": "privacy-mentor",
            "meeting_link": "https://cal.com/privacy-mentor",
            "is_available_for_mentoring": True,
            "max_mentees": 4,
        },
    ).status_code == 200

    public = client.get(f"/profile/{payload['user_id']}")
    assert public.status_code == 200
    public_body = public.json()
    assert public_body["alumni_profile"]["company"] == "Example Corp"
    assert public_body["alumni_profile"]["meeting_link"] == "https://cal.com/privacy-mentor"
    assert not _contains_key(public_body, "email")
    assert not _contains_key(public_body, "max_mentees")

    mentors = client.get("/alumni")
    assert mentors.status_code == 200
    mentor = next(m for m in mentors.json() if m["user_id"] == payload["user_id"])
    assert mentor["full_name"] == "Privacy Mentor"
    assert mentor["meeting_link"] == "https://cal.com/privacy-mentor"
    assert not _contains_key(mentors.json(), "email")


def test_private_profile_still_requires_authentication(client):
    assert client.get("/profile/me").status_code == 401


def test_authenticated_own_profile_keeps_email(client, make_user):
    headers, payload = make_user(email="privacy_owner@example.com")
    res = client.get("/profile/me", headers=headers)
    assert res.status_code == 200
    assert res.json()["email"] == "privacy_owner@example.com"
