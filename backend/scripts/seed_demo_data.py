"""Safe, idempotent demo data seeder for CareerGraph AI.

Creates 10 synthetic students and 5 synthetic alumni mentors using the
application's own security, profile, assessment, roadmap, and mentorship
services. Never modifies or deletes existing records, never truncates tables,
never fakes external GitHub/LinkedIn verification, and never prints passwords.

Usage (from ``backend/``):
    python scripts/seed_demo_data.py --dry-run
    python scripts/seed_demo_data.py --confirm-production
"""

from __future__ import annotations

import argparse
import secrets
import string
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.data.assessments import get_assessment  # noqa: E402
from app.models.assessment import AssessmentAttempt  # noqa: E402
from app.models.mentorship import MentorshipRequest  # noqa: E402
from app.models.profile import AlumniProfile, StudentProfile  # noqa: E402
from app.models.roadmap import Roadmap  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.schemas.assessment import AnswerItem  # noqa: E402
from app.schemas.profile import AlumniProfileUpdate, SkillItem, StudentProfileUpdate  # noqa: E402
from app.services.assessment_service import confirm_skills, grade_attempt, start_attempt  # noqa: E402
from app.services.graph_service import get_graph  # noqa: E402
from app.services.mentorship_service import accept_request, create_request, decline_request  # noqa: E402
from app.services.profile_service import upsert_alumni_profile, upsert_student_profile  # noqa: E402
from app.services.roadmap_service import (  # noqa: E402
    STATE_COMPLETED,
    STATE_IN_PROGRESS,
    generate_roadmap,
    get_active_roadmap,
    update_step_state,
)
from app.utils.security import hash_password  # noqa: E402

DEFAULT_CREDENTIALS_PATH = PROJECT_ROOT / "DEMO_CREDENTIALS.txt"

# 10 synthetic students: 3 ML Engineer, 2 Python Developer, 2 Data Analyst,
# 2 Full Stack Developer, 1 AI Engineer.
DEMO_STUDENTS: Tuple[Dict[str, Any], ...] = (
    {
        "email": "aarav.ml@demo.example.com",
        "full_name": "Aarav Sharma",
        "college": "National Institute of Technology Surat",
        "degree": "B.Tech Computer Science",
        "current_year": 4,
        "graduation_year": 2027,
        "cgpa": 8.6,
        "target_role": "ML Engineer",
        "target_timeline_months": 6,
        "bio": "Final-year CS student focusing on supervised learning pipelines and model evaluation.",
        "skills": [
            {"name": "Python", "level": "advanced", "source": "self"},
            {"name": "NumPy", "level": "intermediate", "source": "self"},
            {"name": "Pandas", "level": "intermediate", "source": "self"},
            {"name": "Statistics", "level": "intermediate", "source": "self"},
            {"name": "Git", "level": "intermediate", "source": "self"},
        ],
        "assessment": {"key": "python-fundamentals", "pass_all": True},
        "roadmap_progress": [("SQL", STATE_COMPLETED), ("Scikit-learn", STATE_IN_PROGRESS)],
    },
    {
        "email": "meera.ml@demo.example.com",
        "full_name": "Meera Nair",
        "college": "College of Engineering Pune",
        "degree": "B.E. Information Technology",
        "current_year": 3,
        "graduation_year": 2028,
        "cgpa": 8.2,
        "target_role": "ML Engineer",
        "target_timeline_months": 9,
        "bio": "Building foundational Python and tabular data workflows toward ML engineering.",
        "skills": [
            {"name": "Python", "level": "intermediate", "source": "self"},
            {"name": "SQL", "level": "intermediate", "source": "self"},
            {"name": "Git", "level": "beginner", "source": "self"},
        ],
        "assessment": {"key": "data-analysis-with-python", "pass_all": True},
        "roadmap_progress": [("Statistics", STATE_COMPLETED)],
    },
    {
        "email": "kabir.ml@demo.example.com",
        "full_name": "Kabir Verma",
        "college": "Delhi Technological University",
        "degree": "B.Tech Software Engineering",
        "current_year": 4,
        "graduation_year": 2027,
        "cgpa": 8.9,
        "target_role": "ML Engineer",
        "target_timeline_months": 4,
        "bio": "Practicing scikit-learn modeling, Linux tooling, and reproducible experiments.",
        "skills": [
            {"name": "Python", "level": "advanced", "source": "self"},
            {"name": "NumPy", "level": "advanced", "source": "self"},
            {"name": "Pandas", "level": "advanced", "source": "self"},
            {"name": "Scikit-learn", "level": "intermediate", "source": "self"},
            {"name": "Machine Learning", "level": "intermediate", "source": "self"},
            {"name": "SQL", "level": "intermediate", "source": "self"},
        ],
        "assessment": {"key": "devops-and-tooling", "pass_all": True},
        "roadmap_progress": [("Statistics", STATE_IN_PROGRESS)],
    },
    {
        "email": "rohan.py@demo.example.com",
        "full_name": "Rohan Kulkarni",
        "college": "College of Engineering Pune",
        "degree": "B.Tech Computer Engineering",
        "current_year": 4,
        "graduation_year": 2027,
        "cgpa": 8.4,
        "target_role": "Python Developer",
        "target_timeline_months": 6,
        "bio": "Backend-focused student learning FastAPI services, SQL schemas, and unit testing.",
        "skills": [
            {"name": "Python", "level": "advanced", "source": "self"},
            {"name": "SQL", "level": "intermediate", "source": "self"},
            {"name": "Git", "level": "intermediate", "source": "self"},
            {"name": "Object-Oriented Programming", "level": "intermediate", "source": "self"},
        ],
        "assessment": {"key": "backend-engineering", "pass_all": True},
        "roadmap_progress": [("PostgreSQL", STATE_COMPLETED), ("Docker", STATE_IN_PROGRESS)],
    },
    {
        "email": "ananya.py@demo.example.com",
        "full_name": "Ananya Iyer",
        "college": "PSG College of Technology",
        "degree": "M.Sc. Computer Science",
        "current_year": 2,
        "graduation_year": 2027,
        "cgpa": 8.7,
        "target_role": "Python Developer",
        "target_timeline_months": 5,
        "bio": "Exploring REST API design, automated testing, and containerized Python apps.",
        "skills": [
            {"name": "Python", "level": "intermediate", "source": "self"},
            {"name": "FastAPI", "level": "intermediate", "source": "self"},
            {"name": "REST APIs", "level": "intermediate", "source": "self"},
            {"name": "Linux", "level": "beginner", "source": "self"},
        ],
        "assessment": {"key": "databases-and-sql", "pass_all": True},
        "roadmap_progress": [("Git", STATE_COMPLETED)],
    },
    {
        "email": "priya.da@demo.example.com",
        "full_name": "Priya Menon",
        "college": "Vellore Institute of Technology",
        "degree": "B.Tech Data Science",
        "current_year": 3,
        "graduation_year": 2028,
        "cgpa": 8.5,
        "target_role": "Data Analyst",
        "target_timeline_months": 6,
        "bio": "Working on SQL reporting, Pandas cleaning, and clear statistical storytelling.",
        "skills": [
            {"name": "SQL", "level": "advanced", "source": "self"},
            {"name": "Python", "level": "intermediate", "source": "self"},
            {"name": "Pandas", "level": "intermediate", "source": "self"},
        ],
        "assessment": {"key": "statistics-and-visualization", "pass_all": True},
        "roadmap_progress": [("NumPy", STATE_COMPLETED), ("PostgreSQL", STATE_IN_PROGRESS)],
    },
    {
        "email": "dev.da@demo.example.com",
        "full_name": "Devansh Patel",
        "college": "National Institute of Technology Surat",
        "degree": "B.Tech Electronics & Computing",
        "current_year": 4,
        "graduation_year": 2027,
        "cgpa": 7.9,
        "target_role": "Data Analyst",
        "target_timeline_months": 4,
        "bio": "Transitioning from spreadsheets to reproducible Python and PostgreSQL analytics.",
        "skills": [
            {"name": "SQL", "level": "intermediate", "source": "self"},
            {"name": "Data Visualization", "level": "intermediate", "source": "self"},
            {"name": "Statistics", "level": "beginner", "source": "self"},
        ],
        "assessment": {"key": "data-analysis-with-python", "pass_all": False},
        "roadmap_progress": [("Python", STATE_IN_PROGRESS)],
    },
    {
        "email": "sana.fs@demo.example.com",
        "full_name": "Sana Siddiqui",
        "college": "Jadavpur University",
        "degree": "B.E. Computer Science",
        "current_year": 4,
        "graduation_year": 2027,
        "cgpa": 8.8,
        "target_role": "Full Stack Developer",
        "target_timeline_months": 6,
        "bio": "Building accessible React frontends backed by Node.js and relational databases.",
        "skills": [
            {"name": "JavaScript", "level": "advanced", "source": "self"},
            {"name": "HTML", "level": "advanced", "source": "self"},
            {"name": "CSS", "level": "intermediate", "source": "self"},
            {"name": "React", "level": "intermediate", "source": "self"},
            {"name": "Git", "level": "intermediate", "source": "self"},
        ],
        "assessment": {"key": "javascript-and-typescript", "pass_all": True},
        "roadmap_progress": [("Node.js", STATE_COMPLETED), ("SQL", STATE_IN_PROGRESS)],
    },
    {
        "email": "vikram.fs@demo.example.com",
        "full_name": "Vikramaditya Rao",
        "college": "RV College of Engineering",
        "degree": "B.E. Information Science",
        "current_year": 3,
        "graduation_year": 2028,
        "cgpa": 8.1,
        "target_role": "Full Stack Developer",
        "target_timeline_months": 8,
        "bio": "Strengthening TypeScript, REST APIs, and end-to-end web application architecture.",
        "skills": [
            {"name": "HTML", "level": "intermediate", "source": "self"},
            {"name": "CSS", "level": "intermediate", "source": "self"},
            {"name": "JavaScript", "level": "intermediate", "source": "self"},
            {"name": "SQL", "level": "beginner", "source": "self"},
        ],
        "assessment": {"key": "react-fundamentals", "pass_all": True},
        "roadmap_progress": [("REST APIs", STATE_IN_PROGRESS)],
    },
    {
        "email": "tara.ai@demo.example.com",
        "full_name": "Tara Deshmukh",
        "college": "Delhi Technological University",
        "degree": "B.Tech Artificial Intelligence",
        "current_year": 4,
        "graduation_year": 2027,
        "cgpa": 9.1,
        "target_role": "AI Engineer",
        "target_timeline_months": 5,
        "bio": "Focused on applied NLP, model evaluation, and production-ready inference services.",
        "skills": [
            {"name": "Python", "level": "advanced", "source": "self"},
            {"name": "NumPy", "level": "intermediate", "source": "self"},
            {"name": "Pandas", "level": "intermediate", "source": "self"},
            {"name": "Machine Learning", "level": "intermediate", "source": "self"},
            {"name": "Natural Language Processing", "level": "intermediate", "source": "self"},
        ],
        "assessment": {"key": "python-fundamentals", "pass_all": True},
        "roadmap_progress": [("Statistics", STATE_COMPLETED), ("Scikit-learn", STATE_IN_PROGRESS)],
    },
)

# 5 synthetic alumni mentors: 1 each for ML, Python, Data Analytics, Full Stack, AI.
DEMO_ALUMNI: Tuple[Dict[str, Any], ...] = (
    {
        "email": "mentor.ml@demo.example.com",
        "full_name": "Dr. Siddharth Bose",
        "company": "FinSight Labs (Demo)",
        "job_title": "Lead Machine Learning Engineer",
        "years_of_experience": 8,
        "college": "National Institute of Technology Surat",
        "graduation_year": 2018,
        "expertise_areas": ["Python", "Machine Learning", "Scikit-learn", "Deep Learning", "PyTorch"],
        "bio": "Mentoring students on ML system design, feature pipelines, and model validation.",
        "is_available_for_mentoring": True,
        "max_mentees": 3,
    },
    {
        "email": "mentor.py@demo.example.com",
        "full_name": "Neha Chawla",
        "company": "CloudScale Systems (Demo)",
        "job_title": "Senior Python Backend Engineer",
        "years_of_experience": 6,
        "college": "College of Engineering Pune",
        "graduation_year": 2020,
        "expertise_areas": ["Python", "FastAPI", "REST APIs", "PostgreSQL", "Unit Testing", "Docker"],
        "bio": "Helping Python learners bridge API design, SQL indexing, and maintainable tests.",
        "is_available_for_mentoring": True,
        "max_mentees": 3,
    },
    {
        "email": "mentor.da@demo.example.com",
        "full_name": "Arjun Subramanian",
        "company": "RetailPulse Analytics (Demo)",
        "job_title": "Principal Data Analyst",
        "years_of_experience": 7,
        "college": "Vellore Institute of Technology",
        "graduation_year": 2019,
        "expertise_areas": ["SQL", "Pandas", "Data Visualization", "Statistics", "PostgreSQL"],
        "bio": "Guiding aspiring analysts on metric definitions, SQL debugging, and executive charts.",
        "is_available_for_mentoring": True,
        "max_mentees": 3,
    },
    {
        "email": "mentor.fs@demo.example.com",
        "full_name": "Ritika Banerjee",
        "company": "WebCraft Studio (Demo)",
        "job_title": "Staff Full Stack Engineer",
        "years_of_experience": 9,
        "college": "Jadavpur University",
        "graduation_year": 2017,
        "expertise_areas": ["JavaScript", "TypeScript", "React", "Node.js", "SQL", "REST APIs"],
        "bio": "Coaching full-stack students on React state architecture and backend reliability.",
        "is_available_for_mentoring": True,
        "max_mentees": 3,
    },
    {
        "email": "mentor.ai@demo.example.com",
        "full_name": "Karan Malhotra",
        "company": "AppliedIntelligence Co (Demo)",
        "job_title": "Applied AI Engineer",
        "years_of_experience": 5,
        "college": "Delhi Technological University",
        "graduation_year": 2021,
        "expertise_areas": ["Python", "Machine Learning", "Natural Language Processing", "Linux", "Docker"],
        "bio": "Advising students on NLP retrieval pipelines, guardrails, and deployment trade-offs.",
        "is_available_for_mentoring": True,
        "max_mentees": 3,
    },
)

# Deterministic mentorship requests linking students to domain-matched alumni.
DEMO_MENTORSHIPS: Tuple[Dict[str, str], ...] = (
    {
        "student_email": "aarav.ml@demo.example.com",
        "alumni_email": "mentor.ml@demo.example.com",
        "message": "Looking for feedback on transitioning from notebooks to Scikit-learn pipelines.",
        "target_status": "accepted",
    },
    {
        "student_email": "meera.ml@demo.example.com",
        "alumni_email": "mentor.ml@demo.example.com",
        "message": "Would appreciate advice on prioritizing Statistics before Scikit-learn.",
        "target_status": "pending",
    },
    {
        "student_email": "rohan.py@demo.example.com",
        "alumni_email": "mentor.py@demo.example.com",
        "message": "Seeking guidance on structuring FastAPI tests and PostgreSQL migrations.",
        "target_status": "accepted",
    },
    {
        "student_email": "priya.da@demo.example.com",
        "alumni_email": "mentor.da@demo.example.com",
        "message": "Hoping to review portfolio SQL queries and Pandas case studies.",
        "target_status": "pending",
    },
    {
        "student_email": "sana.fs@demo.example.com",
        "alumni_email": "mentor.fs@demo.example.com",
        "message": "Interested in TypeScript migration tips for my React and Node.js project.",
        "target_status": "declined",
    },
    {
        "student_email": "tara.ai@demo.example.com",
        "alumni_email": "mentor.ai@demo.example.com",
        "message": "Would love guidance on grounding NLP retrieval pipelines safely.",
        "target_status": "accepted",
    },
)


def _generate_demo_password(length: int = 14) -> str:
    """Generates a random strong password satisfying RegisterRequest policy."""
    upper = secrets.choice(string.ascii_uppercase)
    lower = secrets.choice(string.ascii_lowercase)
    digit = secrets.choice(string.digits)
    symbol = secrets.choice("!@#$%^&*")
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    rest = [secrets.choice(alphabet) for _ in range(max(4, length - 4))]
    chars = [upper, lower, digit, symbol, *rest]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def _is_remote_or_production_db(database_url: str) -> bool:
    return not database_url.strip().lower().startswith("sqlite")


def _seed_assessment(db: Session, user: User, spec: Dict[str, Any]) -> bool:
    """Runs one deterministic assessment attempt for ``user`` if none exists."""
    existing = (
        db.query(AssessmentAttempt)
        .filter(
            AssessmentAttempt.user_id == user.id,
            AssessmentAttempt.assessment_key == spec["key"],
        )
        .first()
    )
    if existing is not None:
        return False

    record = get_assessment(spec["key"])
    if not record:
        return False

    started = start_attempt(db, user, spec["key"])
    attempt_id = started["attempt"].id
    answers: List[AnswerItem] = []
    for index, question in enumerate(record["questions"]):
        correct_idx = int(question["answer_index"])
        if spec.get("pass_all", True) or index % 2 == 0:
            chosen = correct_idx
        else:
            chosen = (correct_idx + 1) % len(question["options"])
        answers.append(AnswerItem(question_id=question["id"], chosen_index=chosen))

    graded = grade_attempt(db, user, attempt_id, answers)
    if graded and graded.suggested_skills:
        confirm_skills(db, user, attempt_id, graded.suggested_skills)
    return True


def _seed_roadmap(db: Session, user: User, target_role: str, progress_items: List[Tuple[str, str]]) -> bool:
    """Creates an active roadmap and sets initial step states if none exists."""
    if get_active_roadmap(db, user) is not None:
        return False

    graph = get_graph()
    roadmap = generate_roadmap(
        db,
        user,
        graph,
        occupation_name=target_role,
        target_source="profile.target_role",
    )
    if roadmap is None:
        return False

    for skill, state in progress_items:
        update_step_state(db, user, roadmap, skill, state)
    return True


def _write_credentials_file(path: Path, entries: List[Tuple[str, str, str, str]]) -> None:
    existing_passwords: Dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "| password: " not in line:
                continue
            head, pwd = line.split("| password: ", 1)
            email_token = head.strip().split()[-1]
            if pwd and not pwd.startswith("(existing account preserved"):
                existing_passwords[email_token] = pwd

    lines = [
        "# CareerGraph AI — Synthetic Demo Credentials (LOCAL ONLY — DO NOT COMMIT)",
        "# Re-run of seed_demo_data.py preserves existing accounts without rotating passwords.",
        "",
    ]
    for role, target_or_domain, email, secret_note in entries:
        final_secret = existing_passwords.get(email, secret_note) if secret_note.startswith("(") else secret_note
        lines.append(f"[{role}] ({target_or_domain}) {email} | password: {final_secret}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_seed(
    *,
    db: Session,
    dry_run: bool = False,
    credentials_path: Optional[Path] = DEFAULT_CREDENTIALS_PATH,
) -> Dict[str, Any]:
    """Idempotently seeds 10 synthetic students and 5 synthetic alumni."""
    demo_emails = {item["email"] for item in (*DEMO_STUDENTS, *DEMO_ALUMNI)}
    existing_users = {
        user.email: user
        for user in db.query(User).filter(User.email.in_(demo_emails)).all()
    }
    total_existing_all = db.query(User).count()
    existing_non_demo_users = total_existing_all - len(existing_users)

    summary: Dict[str, Any] = {
        "dry_run": dry_run,
        "existing_non_demo_users": existing_non_demo_users,
        "students_created": 0,
        "students_reused": 0,
        "alumni_created": 0,
        "alumni_reused": 0,
        "student_profiles_created": 0,
        "alumni_profiles_created": 0,
        "assessments_created": 0,
        "roadmaps_created": 0,
        "mentorship_requests_created": 0,
        "credentials_file": str(credentials_path) if credentials_path and not dry_run else None,
    }

    if dry_run:
        for spec in DEMO_STUDENTS:
            user = existing_users.get(spec["email"])
            if user is None:
                summary["students_created"] += 1
                summary["student_profiles_created"] += 1
                summary["assessments_created"] += 1
                summary["roadmaps_created"] += 1
            else:
                summary["students_reused"] += 1
                if db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first() is None:
                    summary["student_profiles_created"] += 1
                if db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id).first() is None:
                    summary["assessments_created"] += 1
                if get_active_roadmap(db, user) is None:
                    summary["roadmaps_created"] += 1

        for spec in DEMO_ALUMNI:
            user = existing_users.get(spec["email"])
            if user is None:
                summary["alumni_created"] += 1
                summary["alumni_profiles_created"] += 1
            else:
                summary["alumni_reused"] += 1
                if db.query(AlumniProfile).filter(AlumniProfile.user_id == user.id).first() is None:
                    summary["alumni_profiles_created"] += 1

        for req in DEMO_MENTORSHIPS:
            s_user = existing_users.get(req["student_email"])
            a_user = existing_users.get(req["alumni_email"])
            if s_user is None or a_user is None:
                summary["mentorship_requests_created"] += 1
            else:
                exists = (
                    db.query(MentorshipRequest)
                    .filter(
                        MentorshipRequest.student_id == s_user.id,
                        MentorshipRequest.alumni_id == a_user.id,
                    )
                    .first()
                )
                if exists is None:
                    summary["mentorship_requests_created"] += 1
        return summary

    credential_entries: List[Tuple[str, str, str, str]] = []
    users_by_email: Dict[str, User] = dict(existing_users)

    # 1. Seed alumni first so mentorship matching and requests can reference them.
    for spec in DEMO_ALUMNI:
        user = users_by_email.get(spec["email"])
        if user is None:
            raw_password = _generate_demo_password()
            user = User(
                email=spec["email"],
                full_name=spec["full_name"],
                hashed_password=hash_password(raw_password),
                role=UserRole.ALUMNI,
                is_active=True,
                is_verified=False,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            users_by_email[spec["email"]] = user
            summary["alumni_created"] += 1
            credential_entries.append(
                ("alumni", spec["job_title"], spec["email"], raw_password)
            )
        else:
            summary["alumni_reused"] += 1
            credential_entries.append(
                ("alumni", spec["job_title"], spec["email"], "(existing account preserved)")
            )

        if db.query(AlumniProfile).filter(AlumniProfile.user_id == user.id).first() is None:
            upsert_alumni_profile(
                user,
                AlumniProfileUpdate(
                    company=spec["company"],
                    job_title=spec["job_title"],
                    years_of_experience=spec["years_of_experience"],
                    college=spec["college"],
                    graduation_year=spec["graduation_year"],
                    expertise_areas=spec["expertise_areas"],
                    bio=spec["bio"],
                    is_available_for_mentoring=spec["is_available_for_mentoring"],
                    max_mentees=spec["max_mentees"],
                ),
                db,
            )
            summary["alumni_profiles_created"] += 1

    # 2. Seed students, profiles, assessments, and roadmaps.
    for spec in DEMO_STUDENTS:
        user = users_by_email.get(spec["email"])
        if user is None:
            raw_password = _generate_demo_password()
            user = User(
                email=spec["email"],
                full_name=spec["full_name"],
                hashed_password=hash_password(raw_password),
                role=UserRole.STUDENT,
                is_active=True,
                is_verified=False,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            users_by_email[spec["email"]] = user
            summary["students_created"] += 1
            credential_entries.append(
                ("student", spec["target_role"], spec["email"], raw_password)
            )
        else:
            summary["students_reused"] += 1
            credential_entries.append(
                ("student", spec["target_role"], spec["email"], "(existing account preserved)")
            )

        if db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first() is None:
            upsert_student_profile(
                user,
                StudentProfileUpdate(
                    college=spec["college"],
                    degree=spec["degree"],
                    current_year=spec["current_year"],
                    graduation_year=spec["graduation_year"],
                    cgpa=spec["cgpa"],
                    target_role=spec["target_role"],
                    target_timeline_months=spec["target_timeline_months"],
                    bio=spec["bio"],
                    skills=[SkillItem(**s) for s in spec["skills"]],
                ),
                db,
            )
            summary["student_profiles_created"] += 1

        if _seed_assessment(db, user, spec["assessment"]):
            summary["assessments_created"] += 1

        if _seed_roadmap(db, user, spec["target_role"], spec["roadmap_progress"]):
            summary["roadmaps_created"] += 1

    # 3. Seed mentorship requests using matching + request lifecycle services.
    for req in DEMO_MENTORSHIPS:
        student = users_by_email[req["student_email"]]
        alumni = users_by_email[req["alumni_email"]]
        existing_req = (
            db.query(MentorshipRequest)
            .filter(
                MentorshipRequest.student_id == student.id,
                MentorshipRequest.alumni_id == alumni.id,
            )
            .first()
        )
        if existing_req is not None:
            continue

        created = create_request(db, student, alumni.id, req["message"])
        if req["target_status"] == "accepted":
            accept_request(db, alumni, created.id)
        elif req["target_status"] == "declined":
            decline_request(db, alumni, created.id)
        summary["mentorship_requests_created"] += 1

    if credentials_path is not None:
        _write_credentials_file(credentials_path, credential_entries)

    return summary


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Seed safe synthetic demo data.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Inspect the target database and report planned inserts without writing.",
    )
    parser.add_argument(
        "--confirm-production",
        action="store_true",
        help="Required explicit confirmation before writing to PostgreSQL / Neon.",
    )
    parser.add_argument(
        "--credentials-file",
        type=Path,
        default=DEFAULT_CREDENTIALS_PATH,
        help="Local gitignored file where generated demo credentials are written.",
    )
    args = parser.parse_args(argv)

    settings = get_settings()
    db_url = settings.DATABASE_URL
    is_remote = _is_remote_or_production_db(db_url)

    if is_remote and not args.dry_run and not args.confirm_production:
        print(
            "[BLOCKED] Refusing to write to non-SQLite/Neon database without "
            "--confirm-production. Run with --dry-run first to inspect planned changes."
        )
        return 2

    connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    engine = create_engine(db_url, connect_args=connect_args, pool_pre_ping=True)
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionFactory()
    try:
        summary = run_seed(
            db=db,
            dry_run=args.dry_run,
            credentials_path=args.credentials_file,
        )
    finally:
        db.close()
        engine.dispose()

    mode = "DRY-RUN" if summary["dry_run"] else "SEEDED"
    print(f"[{mode}] Database scheme: {db_url.split('://', 1)[0]}")
    print(f"  Existing non-demo users untouched: {summary['existing_non_demo_users']}")
    print(
        f"  Students: created={summary['students_created']}, reused={summary['students_reused']}, "
        f"profiles_created={summary['student_profiles_created']}"
    )
    print(
        f"  Alumni:   created={summary['alumni_created']}, reused={summary['alumni_reused']}, "
        f"profiles_created={summary['alumni_profiles_created']}"
    )
    print(
        f"  Records created: assessments={summary['assessments_created']}, "
        f"roadmaps={summary['roadmaps_created']}, "
        f"mentorships={summary['mentorship_requests_created']}"
    )
    if summary["credentials_file"]:
        print(f"  Demo credentials written locally to: {summary['credentials_file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
