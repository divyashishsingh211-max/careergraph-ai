"""
Career routes — Phase 4: Skill gaps & career readiness.

GET /career/occupations          list the occupation catalog
GET /career/occupations/{key}    one occupation with its required skills
GET /career/gap-analysis         deterministic readiness analysis for the
                                 current user against a target occupation

Route → Schema validation → Service (business logic) → Response.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.data import esco as esco_data
from app.data.occupations import get_occupation, list_occupations
from app.database.session import get_db
from app.models.profile import StudentProfile
from app.models.user import User, UserRole
from app.schemas.career import (
    EscoDatasetMetadata,
    EscoOccupationDetail,
    EscoOccupationSummary,
    OccupationDetail,
    OccupationRecommendationsResponse,
    OccupationSummary,
    SkillGapResponse,
)
from app.services.occupation_recommender import recommend_for_user
from app.services.skill_gap_service import analyze_skill_gap, get_profile_skills
from app.utils.security import get_current_user

router = APIRouter(prefix="/career", tags=["Career Intelligence (Phase 4)"])


def _require_student(current_user: User) -> None:
    if current_user.role not in (UserRole.STUDENT, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Skill-gap analysis is only available for student accounts.",
        )


@router.get(
    "/occupations",
    response_model=List[OccupationSummary],
    summary="List the target-occupation catalog",
)
def list_all_occupations(current_user: User = Depends(get_current_user)):
    """Returns every curated target occupation with a short summary."""
    return list_occupations()


@router.get(
    "/occupations/{key}",
    response_model=OccupationDetail,
    summary="Get a single occupation with its required and optional skills",
)
def get_one_occupation(
    key: str,
    current_user: User = Depends(get_current_user),
):
    """Returns an occupation by key, name, or alias."""
    occupation = get_occupation(key)
    if not occupation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown occupation '{key}'.",
        )
    return OccupationDetail(
        key=occupation["key"],
        name=occupation["name"],
        category=occupation["category"],
        description=occupation["description"],
        required_skill_count=len(occupation.get("required_skills", [])),
        source=occupation.get("source", "curated"),
        required_skills=[r["name"] for r in occupation.get("required_skills", [])],
        optional_skills=[o["name"] for o in occupation.get("optional_skills", [])],
    )


@router.get(
    "/gap-analysis",
    response_model=SkillGapResponse,
    summary="Compute deterministic skill-gap and readiness for a target occupation",
)
def gap_analysis(
    occupation: Optional[str] = Query(
        None,
        description="Occupation key/name/alias. Defaults to your saved target role.",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Deterministic, explainable readiness analysis.

    - Uses the user's saved skill inventory (StudentProfile.skills).
    - Uses the requested occupation, otherwise the student's saved target_role.
    - Returns matched/missing required skills, bonus skills, unknown skills,
      a per-skill contribution breakdown, and an explanation.
    """
    _require_student(current_user)

    target = occupation
    source = "request"
    if not target:
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
        target = profile.target_role if profile else None
        source = "profile.target_role"

    if not target:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "No target occupation selected. Set a target role on your profile "
                "or pass the 'occupation' query parameter."
            ),
        )

    result = analyze_skill_gap(get_profile_skills(db, current_user), target)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown occupation '{target}'.",
        )

    result.target_source = source
    return result


# ---------------------------------------------------------------------------
# Phase C: real ESCO occupation reference subset
# ---------------------------------------------------------------------------

@router.get(
    "/esco/metadata",
    response_model=EscoDatasetMetadata,
    summary="ESCO subset version, source and attribution",
)
def get_esco_metadata(current_user: User = Depends(get_current_user)):
    """Returns the exact ESCO dataset version and licence note."""
    return esco_data.metadata()


@router.get(
    "/esco/occupations",
    response_model=List[EscoOccupationSummary],
    summary="List the real ESCO occupation reference subset",
)
def list_esco_occupations(current_user: User = Depends(get_current_user)):
    """
    Returns the imported ESCO subset with genuine ESCO URIs and codes.

    This is reference data for occupation discovery. It is separate from the
    curated readiness catalog at ``/career/occupations``.
    """
    return esco_data.list_occupations()


@router.get(
    "/esco/occupations/{key}",
    response_model=EscoOccupationDetail,
    summary="Get one ESCO occupation with its real skill links",
)
def get_esco_occupation(
    key: str,
    current_user: User = Depends(get_current_user),
):
    """Looks up an ESCO occupation by snapshot key, ESCO code, or URI."""
    occupation = esco_data.get_occupation(key)
    if not occupation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown ESCO occupation '{key}'.",
        )
    return {
        **occupation,
        "essential_skill_count": len(occupation.get("essential_skills") or []),
        "optional_skill_count": len(occupation.get("optional_skills") or []),
        "source": "esco",
    }


# ---------------------------------------------------------------------------
# Phase D: transparent resume-to-occupation similarity baseline
# ---------------------------------------------------------------------------

@router.get(
    "/recommendations",
    response_model=OccupationRecommendationsResponse,
    summary="Rank O*NET IT occupations by lexical similarity to your resume",
)
def occupation_recommendations(
    limit: int = Query(
        5,
        ge=1,
        le=20,
        description="Maximum number of ranked occupations to return.",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Transparent, deterministic TF-IDF cosine baseline over real O*NET data.

    Uses the authenticated student's latest resume text plus confirmed
    profile skills and target role. The resume is never returned or logged.
    Similarity is word overlap only, not a probability of employment.
    """
    _require_student(current_user)
    payload = recommend_for_user(db, current_user, limit=limit)
    if not payload["recommendations"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Not enough readable profile data to generate recommendations. "
                "Upload a resume or add skills / a target role to your profile."
            ),
        )
    return payload
