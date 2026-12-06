"""
Career schemas — Pydantic models for Phase 4: Skill gaps & career readiness.

Separates DB models from API response models, consistent with the rest of the
project. The readiness score is deterministic and computed entirely in
``app/services/skill_gap_service.py`` — no LLM is involved.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class OccupationSummary(BaseModel):
    key: str
    name: str
    category: str
    description: str
    required_skill_count: int
    source: str = "curated"


class OccupationDetail(OccupationSummary):
    required_skills: List[str] = []
    optional_skills: List[str] = []


class SkillAssessment(BaseModel):
    """A single required (or bonus) skill judged against the user's inventory."""
    name: str
    category: Optional[str] = None
    weight: int = Field(..., ge=1, le=5)
    matched: bool
    user_level: Optional[str] = None
    rationale: str = ""


class SkillContribution(BaseModel):
    """Per-skill contribution to the readiness score, for explainability."""
    name: str
    weight: int
    matched: bool


class SkillGapRequest(BaseModel):
    occupation: Optional[str] = Field(
        None,
        description=(
            "Occupation key, name, or alias (e.g. 'backend-developer' or "
            "'Backend Developer'). Defaults to the student's saved target_role."
        ),
    )


class SkillGapResponse(BaseModel):
    occupation_key: str
    occupation_name: str
    occupation_category: str
    target_source: str = Field(
        ...,
        description="Where the occupation was taken from: 'request' or 'profile.target_role'.",
    )
    readiness_score: int = Field(..., ge=0, le=100)
    readiness_band: str
    matched_count: int
    required_count: int
    matched_skills: List[SkillAssessment] = []
    missing_skills: List[SkillAssessment] = []
    bonus_skills: List[SkillAssessment] = []
    missing_bonus_skills: List[SkillAssessment] = []
    unknown_skills: List[str] = []
    contributions: List[SkillContribution] = []
    explanation: str
    disclaimer: str


# ---------------------------------------------------------------------------
# Phase C: real ESCO occupation reference subset
# ---------------------------------------------------------------------------

class EscoSkill(BaseModel):
    """A real ESCO skill link from an occupation record."""

    uri: str
    name: str
    type: str = "skill"


class EscoOccupationSummary(BaseModel):
    key: str
    uri: str
    code: str
    name: str
    description: str
    essential_skill_count: int
    optional_skill_count: int
    source: str = "esco"


class EscoOccupationDetail(EscoOccupationSummary):
    aliases: List[str] = []
    essential_skills: List[EscoSkill] = []
    optional_skills: List[EscoSkill] = []


class EscoDatasetMetadata(BaseModel):
    dataset: str
    version: str
    language: str
    source_url: str
    api_url: str
    retrieved_at: str
    licence_note: str
    occupation_count: int


# ---------------------------------------------------------------------------
# Phase D: transparent resume-to-occupation similarity baseline
# ---------------------------------------------------------------------------

class MatchedSoftwareSkill(BaseModel):
    """O*NET software example that contains one of the user's stated skills."""

    skill: str
    onet_example: str
    hot_technology: bool = False


class OccupationRecommendation(BaseModel):
    code: str = Field(..., description="Genuine O*NET-SOC code.")
    title: str
    description: str
    similarity: float = Field(
        ...,
        ge=0,
        le=1,
        description=(
            "TF-IDF cosine similarity in [0, 1]. Word overlap only; not a "
            "probability of employment or qualification."
        ),
    )
    matched_terms: List[str] = []
    matched_software_skills: List[MatchedSoftwareSkill] = []
    evidence_summary: str = Field(
        "",
        description=(
            "Human-readable summary of the lexical/software evidence behind "
            "the similarity score. Not a qualification judgement."
        ),
    )
    onet_url: str


class OccupationRecommendationsResponse(BaseModel):
    input_source: str = Field(
        ...,
        description="'latest_resume' when the user's latest resume text was used, otherwise 'profile_skills'.",
    )
    resume_id: Optional[int] = None
    query_skill_count: int
    recommendations: List[OccupationRecommendation] = []
    dataset: str
    dataset_version: str
    license: str
    attribution: str
    methodology: str
    disclaimer: str
