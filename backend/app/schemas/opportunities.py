"""API schemas for live external opportunity discovery.

These listings come from Jobicy's public remote-jobs API. Every response keeps
the provider name, listing URL, source attribution and fetch time so a client
can always tell what is live, what is cached, and where the original listing
lives. Match scores are a deterministic skill-overlap heuristic, not a
probability of selection by the employer.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class OpportunitySalary(BaseModel):
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    currency: Optional[str] = None
    period: Optional[str] = None


class OpportunityItem(BaseModel):
    id: int
    source: str = "Jobicy"
    title: str
    company: str
    location: str
    remote: bool = True
    employment_types: List[str] = []
    level: Optional[str] = None
    industries: List[str] = []
    url: str = Field(..., description="Original Jobicy listing URL.")
    excerpt: str = ""
    salary: Optional[OpportunitySalary] = None
    published_at: Optional[str] = None
    expires_at: Optional[str] = None
    detected_skills: List[str] = []
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    match_score: int = Field(
        ...,
        ge=0,
        le=100,
        description=(
            "Share of detected job skills already on the student's profile. "
            "A deterministic overlap heuristic, not a hiring probability."
        ),
    )
    match_explanation: str = ""
    attribution: str = "Listing data by Jobicy (jobicy.com)."


class OpportunitySearchResponse(BaseModel):
    available: bool
    stale: bool = False
    cached: bool = False
    fetched_at: Optional[datetime] = None
    source: str = "Jobicy"
    source_url: str = "https://jobicy.com"
    documentation_url: str = "https://jobi.cy/apidocs"
    attribution: str = (
        "Remote job listings are provided by Jobicy and link to the original "
        "Jobicy listing. Jobicy is credited as the source."
    )
    returned_count: int = 0
    items: List[OpportunityItem] = []
    notice: Optional[str] = None
    filters: dict = {}
    methodology: str = (
        "Live remote-listing search through Jobicy's public API, filtered by "
        "keyword, location, industry, level and employment type. Skills are "
        "detected with CareerGraph AI's curated taxonomy; match_score is the "
        "share of detected skills already on the student's profile."
    )
    disclaimer: str = (
        "External listings are remote roles published by Jobicy and may close "
        "or change at any time. Always verify requirements and application "
        "details on the original listing. A match score is not a hiring "
        "prediction or a guarantee of eligibility."
    )
