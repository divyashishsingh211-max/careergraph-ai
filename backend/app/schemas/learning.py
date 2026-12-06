"""API schemas for curated skill learning resources.

Every link points to a real, publicly available resource from official
documentation or a named free provider. The API never claims that a resource
grants a certificate or that completing it proves competence.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class LearningResourceLink(BaseModel):
    title: str
    url: str
    provider: str
    level: str = Field(..., pattern="^(beginner|intermediate|advanced)$")
    kind: str
    official: bool = False
    free: bool = True


class SkillLearningProfile(BaseModel):
    skill: str
    slug: str
    category: Optional[str] = None
    description: str
    why_it_matters: str = ""
    preferred_resource: Optional[LearningResourceLink] = None
    resources: List[LearningResourceLink] = []
    practice_projects: List[str] = []
    prerequisites: List[str] = []
    note: str = (
        "Curated links to official documentation or free learning providers. "
        "They are provided for study, not as an endorsement, and completing one "
        "does not by itself prove competence or grant a certificate."
    )


class LearningCatalogEntry(BaseModel):
    skill: str
    slug: str
    category: Optional[str] = None
    resource_count: int = 0
    has_official_resource: bool = False


class LearningCatalogResponse(BaseModel):
    source: str = "curated"
    supported_skill_count: int
    entries: List[LearningCatalogEntry] = []
    note: str = (
        "CareerGraph AI curates learning links for the skills it can assess. "
        "Links are not automatically availability-checked and may change at the "
        "provider. Completion is self-reported; no certificate data is invented."
    )
