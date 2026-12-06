"""Phase C/D API and recommender tests."""

from app.services.occupation_recommender import recommend_from_text

SECURITY_RESUME = (
    "Security Analyst with hands-on experience configuring firewalls, hardening "
    "Linux servers, performing penetration testing and vulnerability assessments. "
    "Implemented encryption, monitored networks and documented security incidents."
)

FRONTEND_RESUME = (
    "Frontend Developer who builds responsive web applications with React, "
    "JavaScript, HTML and CSS. Developed REST APIs with Node.js, tested with Jest "
    "and deployed with Docker and Git."
)


def test_recommender_is_bounded_and_deterministic():
    first = recommend_from_text(SECURITY_RESUME, limit=5)
    second = recommend_from_text(SECURITY_RESUME, limit=5)
    assert first == second
    assert first
    assert all(0.0 <= item["similarity"] <= 1.0 for item in first)
    assert len(first) == 5
    scores = [item["similarity"] for item in first]
    assert scores == sorted(scores, reverse=True)


def test_recommender_returns_nothing_for_empty_text():
    assert recommend_from_text("", limit=5) == []
    assert recommend_from_text("   ...   ", limit=5) == []


def test_security_profile_ranks_security_occupations():
    titles = [item["title"] for item in recommend_from_text(SECURITY_RESUME, limit=5)]
    assert any("Security" in title or "Penetration" in title for title in titles[:3])


def test_frontend_profile_ranks_web_occupations():
    titles = [item["title"] for item in recommend_from_text(FRONTEND_RESUME, limit=5)]
    assert any("Web" in title for title in titles[:3])


def test_esco_metadata_and_list_require_auth(client):
    assert client.get("/career/esco/metadata").status_code == 401
    assert client.get("/career/esco/occupations").status_code == 401


def test_esco_endpoints_use_real_identifiers(client, make_user):
    headers, _ = make_user(email="esco_api@example.com")

    meta = client.get("/career/esco/metadata", headers=headers)
    assert meta.status_code == 200, meta.text
    assert meta.json()["dataset"] == "ESCO"
    assert meta.json()["occupation_count"] == 30

    listing = client.get("/career/esco/occupations", headers=headers)
    assert listing.status_code == 200
    items = listing.json()
    assert len(items) == 30
    assert all(item["source"] == "esco" for item in items)
    assert all(
        item["uri"].startswith("http://data.europa.eu/esco/occupation/")
        for item in items
    )

    detail = client.get("/career/esco/occupations/software developer", headers=headers)
    assert detail.status_code == 200, detail.text
    payload = detail.json()
    assert payload["code"]
    assert payload["essential_skills"]
    assert payload["essential_skills"][0]["uri"].startswith(
        "http://data.europa.eu/esco/skill/"
    )

    assert (
        client.get("/career/esco/occupations/not-a-real-role", headers=headers).status_code
        == 404
    )


def test_recommendations_require_student_and_profile_data(client, make_user):
    assert client.get("/career/recommendations").status_code == 401

    headers, _ = make_user(email="empty_student@example.com")
    res = client.get("/career/recommendations", headers=headers)
    assert res.status_code == 400
    assert "Upload a resume" in res.json()["detail"]

    alumni_headers, _ = make_user(
        email="recommend_alumni@example.com", role="alumni"
    )
    res = client.get("/career/recommendations", headers=alumni_headers)
    assert res.status_code == 403


def test_recommendations_from_profile_skills(client, make_user):
    headers, _ = make_user(email="profile_reco@example.com")
    update = client.put(
        "/profile/student",
        headers=headers,
        json={
            "target_role": "Security Analyst",
            "skills": [
                {"name": "Networking", "level": "intermediate"},
                {"name": "Linux", "level": "intermediate"},
                {"name": "Penetration Testing", "level": "beginner"},
                {"name": "Cryptography", "level": "beginner"},
            ],
        },
    )
    assert update.status_code == 200, update.text

    res = client.get("/career/recommendations?limit=5", headers=headers)
    assert res.status_code == 200, res.text
    payload = res.json()
    assert payload["input_source"] == "profile_skills"
    assert payload["resume_id"] is None
    assert payload["query_skill_count"] == 4
    assert payload["dataset"] == "O*NET"
    assert payload["dataset_version"] == "31.0"
    assert "CC BY 4.0" in payload["license"]
    assert payload["recommendations"]
    assert payload["recommendations"][0]["code"]
    assert payload["recommendations"][0]["similarity"] > 0
    assert payload["recommendations"][0]["onet_url"].startswith(
        "https://www.onetonline.org/link/summary/"
    )


def test_recommendations_use_latest_resume_without_leaking_text(client, make_user):
    headers, _ = make_user(email="resume_reco@example.com")
    marker = "PRIVATE_MARKER_9f1c"
    resume_text = f"{marker}\n{FRONTEND_RESUME}"
    upload = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("resume.txt", resume_text.encode("utf-8"), "text/plain")},
    )
    assert upload.status_code == 201, upload.text
    resume_id = upload.json()["resume_id"]

    res = client.get("/career/recommendations?limit=5", headers=headers)
    assert res.status_code == 200, res.text
    payload = res.json()
    assert payload["input_source"] == "latest_resume"
    assert payload["resume_id"] == resume_id
    assert payload["recommendations"]
    serialized = res.text
    assert marker not in serialized
    assert "raw_text" not in serialized


def test_recommendations_do_not_use_another_users_resume(client, make_user):
    owner_headers, _ = make_user(email="resume_owner@example.com")
    upload = client.post(
        "/resume/upload",
        headers=owner_headers,
        files={
            "file": (
                "resume.txt",
                SECURITY_RESUME.encode("utf-8"),
                "text/plain",
            )
        },
    )
    assert upload.status_code == 201

    other_headers, _ = make_user(email="resume_other@example.com")
    res = client.get("/career/recommendations", headers=other_headers)
    assert res.status_code == 400


def test_recommendations_limit_validation(client, make_user):
    headers, _ = make_user(email="reco_limits@example.com")
    client.put(
        "/profile/student",
        headers=headers,
        json={"target_role": "Backend Developer", "skills": [{"name": "Python"}]},
    )
    assert client.get("/career/recommendations?limit=0", headers=headers).status_code == 422
    assert client.get("/career/recommendations?limit=21", headers=headers).status_code == 422
    ok = client.get("/career/recommendations?limit=3", headers=headers)
    assert ok.status_code == 200
    assert len(ok.json()["recommendations"]) == 3


def test_recommender_exposes_human_readable_evidence():
    results = recommend_from_text(
        FRONTEND_RESUME,
        limit=3,
        skill_names=["React", "JavaScript", "HTML", "CSS", "Node.js"],
    )
    assert results
    for item in results:
        assert item["evidence_summary"]
        assert "probability" not in item["evidence_summary"].lower()
    assert any(
        "Shared terms" in item["evidence_summary"] for item in results
    )
    # Software evidence is attached from O*NET data when the profile skills
    # appear in the occupation's software examples.
    assert any(
        item["matched_software_skills"] for item in results
    )


def test_reproducible_retrieval_evaluation_meets_documented_floors():
    from scripts.evaluate_recommender import evaluate

    report = evaluate()
    assert report["dataset"] == "O*NET"
    assert report["curated_role_queries"]["query_count"] == 7
    assert report["curated_role_queries"]["top5_hits"] >= 5
    assert report["software_only_self_retrieval"]["top5_rate"] >= 0.90
    assert "neither" in report["interpretation"].lower()
