"""Tests for backend/scripts/seed_demo_data.py and end-to-end seeded journeys."""

import os
from collections import Counter
from pathlib import Path

from app.models.assessment import AssessmentAttempt
from app.models.mentorship import MentorshipRequest
from app.models.profile import AlumniProfile, StudentProfile
from app.models.roadmap import Roadmap
from app.models.user import User, UserRole
from app.utils.security import hash_password
from scripts.seed_demo_data import (
    DEMO_ALUMNI,
    DEMO_STUDENTS,
    main as seed_main,
    run_seed,
)


def _parse_credentials(path: Path) -> dict[str, str]:
    creds: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "| password: " not in line:
            continue
        head, pwd = line.split("| password: ", 1)
        email = head.strip().split()[-1]
        creds[email] = pwd.strip()
    return creds


def test_seed_demo_data_dry_run_makes_no_writes(db_session, tmp_path):
    creds_file = tmp_path / "DEMO_CREDENTIALS.txt"
    summary = run_seed(db=db_session, dry_run=True, credentials_path=creds_file)

    assert summary["dry_run"] is True
    assert summary["students_created"] == 10
    assert summary["alumni_created"] == 5
    assert db_session.query(User).count() == 0
    assert not creds_file.exists()


def test_seed_refuses_remote_db_without_confirm_production(monkeypatch, capsys):
    class FakeSettings:
        DATABASE_URL = "postgresql://user:pass@ep-example.neon.tech/neondb"

    monkeypatch.setattr("scripts.seed_demo_data.get_settings", lambda: FakeSettings())
    exit_code = seed_main([])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert "--confirm-production" in captured.out


def test_seed_demo_data_preserves_existing_users_and_is_idempotent(
    client, db_session, tmp_path, capsys
):
    # Pre-existing real user must never be modified or deleted.
    real_user = User(
        email="real.student@university.edu",
        full_name="Real Existing Student",
        hashed_password=hash_password("RealPass123!"),
        role=UserRole.STUDENT,
        is_active=True,
        is_verified=True,
    )
    db_session.add(real_user)
    db_session.commit()
    db_session.refresh(real_user)
    real_password_hash = real_user.hashed_password

    creds_file = tmp_path / "DEMO_CREDENTIALS.txt"
    first = run_seed(db=db_session, dry_run=False, credentials_path=creds_file)

    assert first["existing_non_demo_users"] == 1
    assert first["students_created"] == 10
    assert first["alumni_created"] == 5
    assert first["student_profiles_created"] == 10
    assert first["alumni_profiles_created"] == 5
    assert first["assessments_created"] == 10
    assert first["roadmaps_created"] == 10
    assert first["mentorship_requests_created"] == 6
    assert creds_file.exists()

    # Exact role distribution check.
    student_profiles = (
        db_session.query(StudentProfile)
        .join(User, StudentProfile.user_id == User.id)
        .filter(User.email.in_([s["email"] for s in DEMO_STUDENTS]))
        .all()
    )
    role_counts = Counter(p.target_role for p in student_profiles)
    assert role_counts == {
        "ML Engineer": 3,
        "Python Developer": 2,
        "Data Analyst": 2,
        "Full Stack Developer": 2,
        "AI Engineer": 1,
    }
    assert (
        db_session.query(AlumniProfile)
        .join(User, AlumniProfile.user_id == User.id)
        .filter(User.email.in_([a["email"] for a in DEMO_ALUMNI]))
        .count()
        == 5
    )

    # Real user remains untouched.
    reloaded_real = db_session.query(User).filter(User.email == "real.student@university.edu").one()
    assert reloaded_real.hashed_password == real_password_hash
    assert reloaded_real.is_verified is True

    # Credentials file has all 15 accounts and none leaked to stdout.
    creds = _parse_credentials(creds_file)
    assert len(creds) == 15
    stdout = capsys.readouterr().out
    for pwd in creds.values():
        assert pwd not in stdout

    # Re-run must be idempotent and keep credentials usable.
    second = run_seed(db=db_session, dry_run=False, credentials_path=creds_file)
    assert second["students_created"] == 0
    assert second["students_reused"] == 10
    assert second["alumni_created"] == 0
    assert second["alumni_reused"] == 5
    assert second["assessments_created"] == 0
    assert second["roadmaps_created"] == 0
    assert second["mentorship_requests_created"] == 0
    assert db_session.query(User).count() == 16
    assert db_session.query(AssessmentAttempt).count() == 10
    assert db_session.query(Roadmap).count() == 10
    assert db_session.query(MentorshipRequest).count() == 6
    assert _parse_credentials(creds_file) == creds

    # End-to-end verification across all 15 demo accounts via FastAPI endpoints.
    for alum in DEMO_ALUMNI:
        login = client.post(
            "/auth/login",
            json={"email": alum["email"], "password": creds[alum["email"]]},
        )
        assert login.status_code == 200, alum["email"]
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        profile = client.get("/profile/me", headers=headers)
        assert profile.status_code == 200
        assert profile.json()["alumni_profile"] is not None

    for stud in DEMO_STUDENTS:
        login = client.post(
            "/auth/login",
            json={"email": stud["email"], "password": creds[stud["email"]]},
        )
        assert login.status_code == 200, stud["email"]
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        assert client.get("/profile/me", headers=headers).status_code == 200
        gap = client.get("/career/gap-analysis", headers=headers)
        assert gap.status_code == 200, stud["email"]
        assert 0 <= gap.json()["readiness_score"] <= 100

        roadmap = client.get("/roadmap", headers=headers)
        assert roadmap.status_code == 200, stud["email"]
        assert roadmap.json()["occupation_key"]

        attempts = client.get("/assessments/attempts", headers=headers)
        assert attempts.status_code == 200
        assert len(attempts.json()) == 1

        advisor = client.post(
            "/intelligence/ask",
            headers=headers,
            json={"question": "How is my readiness score calculated and what should I learn next?"},
        )
        assert advisor.status_code == 200
        assert advisor.json()["sources"]

        matches = client.get("/mentorship/matches", headers=headers)
        assert matches.status_code == 200
        assert len(matches.json()["matches"]) == 5

        reqs = client.get("/mentorship/requests", headers=headers)
        assert reqs.status_code == 200


def test_existing_demo_email_is_never_populated_or_linked(db_session, tmp_path):
    spec = DEMO_STUDENTS[0]
    existing = User(email=spec['email'], full_name='Existing account',
                    hashed_password=hash_password('ExistingPassword123!'),
                    role=UserRole.STUDENT, is_active=True, is_verified=True)
    db_session.add(existing)
    db_session.commit()
    credentials = tmp_path / 'credentials.txt'
    credentials.write_text(f"[student] (old) {spec['email']} | password: stale-password\n")
    preview = run_seed(db=db_session, dry_run=True, credentials_path=credentials)
    result = run_seed(db=db_session, credentials_path=credentials)
    assert preview['student_profiles_created'] == result['student_profiles_created'] == 9
    assert db_session.query(StudentProfile).filter_by(user_id=existing.id).count() == 0
    assert db_session.query(AssessmentAttempt).filter_by(user_id=existing.id).count() == 0
    assert db_session.query(Roadmap).filter_by(user_id=existing.id).count() == 0
    assert db_session.query(MentorshipRequest).filter_by(student_id=existing.id).count() == 0
    assert 'stale-password' not in credentials.read_text()
    if os.name == "posix":
        assert credentials.stat().st_mode & 0o777 == 0o600
