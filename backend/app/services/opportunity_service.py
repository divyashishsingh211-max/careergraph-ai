"""Live remote-opportunity discovery through Jobicy's public jobs API.

Source and terms
----------------
Jobicy publishes a public, key-free remote-jobs API and explicitly permits
use in products when Jobicy is credited and every listing links back to its
Jobicy page. The integration follows those terms:

* the provider is named in every API response and in the UI;
* ``url`` is the original Jobicy listing URL;
* requests are cached and rate-limited by the shared HTTP middleware;
* listings are never presented as CareerGraph-created jobs.

The public API returns listings from the last seven days. Availability can
change at any time, so the UI says "remote listings from Jobicy" rather than
claiming that a vacancy is still open.

Matching
--------
Skills are detected from the listing title/excerpt/description with the same
curated taxonomy used elsewhere in the app. ``match_score`` is simply

    round(100 * matched_detected_skills / detected_skills)

It is an overlap heuristic for ordering results. It is not a trained model,
not a probability, and not a claim that the student is qualified.
"""

from __future__ import annotations

import html
import logging
import re
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from threading import Lock
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
from sqlalchemy.orm import Session

from app.data.skills_taxonomy import TAXONOMY
from app.models.user import User
from app.schemas.opportunities import (
    OpportunityItem,
    OpportunitySalary,
    OpportunitySearchResponse,
)
from app.services.skill_gap_service import get_profile_skills, normalize_user_skills

logger = logging.getLogger(__name__)

JOBICY_API_URL = "https://jobicy.com/api/jobs"
JOBICY_SOURCE_URL = "https://jobicy.com"
JOBICY_DOCS_URL = "https://jobi.cy/apidocs"
PROVIDER_NAME = "Jobicy"
ATTRIBUTION = (
    "Remote job listings are provided by Jobicy and link to the original "
    "Jobicy listing. Jobicy is credited as the source."
)

REQUEST_TIMEOUT_SECONDS = 8.0
CACHE_TTL_SECONDS = 10 * 60
CACHE_MAX_STALE_SECONDS = 6 * 60 * 60
CACHE_MAX_ENTRIES = 64
MAX_JOBS_PER_FETCH = 100
MAX_DESCRIPTION_CHARS = 5_000
MAX_DETECTED_SKILLS = 12
MAX_MISSING_SKILLS = 8
USER_AGENT = (
    "CareerGraphAI/0.1 (+https://github.com/RudraPratap01/careergraph-ai)"
)

DISCLAIMER = (
    "External listings are remote roles published by Jobicy and may close or "
    "change at any time. Always verify requirements and application details on "
    "the original listing. A match score is not a hiring prediction or a "
    "guarantee of eligibility."
)


class ProviderError(RuntimeError):
    """A safe provider failure category. Never contains the API response body."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class ProviderResult:
    available: bool
    jobs: List[Dict[str, Any]]
    last_update: Optional[str] = None
    error: Optional[str] = None


@dataclass(frozen=True)
class CacheEntry:
    fetched_at: datetime
    jobs: List[Dict[str, Any]]
    last_update: Optional[str]


_CACHE: "OrderedDict[Tuple[Any, ...], CacheEntry]" = OrderedDict()
_CACHE_LOCK = Lock()


def clear_cache() -> None:
    """Test/support helper: discard all cached provider responses."""
    with _CACHE_LOCK:
        _CACHE.clear()


def _cache_key(
    *,
    query: Optional[str],
    geo: Optional[str],
    industry: Optional[str],
    level: Optional[str],
    employment_type: Optional[str],
    count: int,
) -> Tuple[Any, ...]:
    return (
        (query or "").strip().casefold(),
        (geo or "").strip().casefold(),
        (industry or "").strip().casefold(),
        (level or "").strip().casefold(),
        (employment_type or "").strip().casefold(),
        int(count),
    )


def _cache_get(key: Tuple[Any, ...], *, now: datetime) -> Tuple[Optional[CacheEntry], bool]:
    """Returns ``(entry, fresh)``; stale entries are returned for fallback."""
    with _CACHE_LOCK:
        entry = _CACHE.get(key)
        if entry is None:
            return None, False
        age = (now - entry.fetched_at).total_seconds()
        if age <= CACHE_TTL_SECONDS:
            _CACHE.move_to_end(key)
            return entry, True
        if age > CACHE_MAX_STALE_SECONDS:
            _CACHE.pop(key, None)
            return None, False
        return entry, False


def _cache_put(key: Tuple[Any, ...], entry: CacheEntry) -> None:
    with _CACHE_LOCK:
        _CACHE[key] = entry
        _CACHE.move_to_end(key)
        while len(_CACHE) > CACHE_MAX_ENTRIES:
            _CACHE.popitem(last=False)


def _clean_text(value: Any, *, limit: int) -> str:
    """Strips HTML tags/entities and collapses whitespace."""
    if value is None:
        return ""
    raw = str(value)
    # Jobicy descriptions are HTML; remove script/style blocks entirely before
    # dropping tags so their contents cannot leak into match text.
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    text = html.unescape(raw)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def _clean_list(value: Any, *, limit: int) -> List[str]:
    """Normalizes a provider list field, ignoring malformed non-list values."""
    if not isinstance(value, (list, tuple)):
        return []
    cleaned: List[str] = []
    for item in value:
        text = _clean_text(item, limit=limit)
        if text:
            cleaned.append(text)
    return cleaned


def _iso_or_none(value: Any) -> Optional[str]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.isoformat()


def _safe_listing_url(value: Any) -> Optional[str]:
    """Only https Jobicy listing URLs are accepted from provider data."""
    raw = str(value or "").strip()
    if not raw:
        return None
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not (host == "jobicy.com" or host.endswith(".jobicy.com")):
        return None
    if parsed.username or parsed.password:
        return None
    return raw


@lru_cache(maxsize=1)
def _skill_patterns() -> Tuple[Tuple[str, re.Pattern[str], Optional[re.Pattern[str]]], ...]:
    """Compiles conservative name/alias matchers once per process."""
    compiled: List[Tuple[str, re.Pattern[str], Optional[re.Pattern[str]]]] = []
    for canonical, config in TAXONOMY.items():
        aliases = {canonical}
        aliases.update(str(alias) for alias in config.get("aliases", []) if str(alias).strip())
        insensitive: List[str] = []
        sensitive: List[str] = []
        for alias in sorted(aliases):
            escaped = re.escape(alias)
            start = r"\b" if re.match(r"^\w", alias) else r"(?<!\S)"
            end = r"\b" if re.search(r"\w$", alias) else r"(?!\w)"
            pattern = f"{start}{escaped}{end}{config.get('negative_lookahead', '')}"
            insensitive.append(pattern)
        for alias in config.get("case_sensitive_aliases", []):
            alias = str(alias)
            if not alias.strip():
                continue
            escaped = re.escape(alias)
            start = r"\b" if re.match(r"^\w", alias) else r"(?<!\S)"
            end = r"\b" if re.search(r"\w$", alias) else r"(?!\w)"
            sensitive.append(
                f"{start}{escaped}{end}{config.get('negative_lookahead', '')}"
            )
        if not insensitive and not sensitive:
            continue
        compiled.append(
            (
                canonical,
                re.compile("|".join(insensitive), re.IGNORECASE) if insensitive else None,
                re.compile("|".join(sensitive)) if sensitive else None,
            )
        )
    return tuple(compiled)


def detect_skills(text: str) -> List[str]:
    """Returns canonical skills whose alias appears in ``text``."""
    haystack = str(text or "")
    if not haystack:
        return []
    detected: List[str] = []
    for canonical, insensitive, sensitive in _skill_patterns():
        if insensitive is not None and insensitive.search(haystack):
            detected.append(canonical)
        elif sensitive is not None and sensitive.search(haystack):
            detected.append(canonical)
        if len(detected) >= MAX_DETECTED_SKILLS:
            break
    return detected


def _user_skill_set(db: Session, user: User) -> set[str]:
    known, _unknown = normalize_user_skills(get_profile_skills(db, user))
    return {item["name"] for item in known}


def _normalize_job(
    raw: Dict[str, Any],
    *,
    user_skills: Iterable[str],
) -> Optional[Dict[str, Any]]:
    """Normalizes one provider listing and adds transparent match evidence."""
    if not isinstance(raw, dict):
        return None
    try:
        job_id = int(raw.get("id"))
    except (TypeError, ValueError):
        return None

    url = _safe_listing_url(raw.get("url"))
    title = _clean_text(raw.get("jobTitle"), limit=200)
    company = _clean_text(raw.get("companyName"), limit=160)
    if not url or not title or not company:
        return None

    description = _clean_text(raw.get("jobDescription"), limit=MAX_DESCRIPTION_CHARS)
    excerpt = _clean_text(raw.get("jobExcerpt"), limit=320) or description[:240]

    detected = detect_skills(" ".join([title, excerpt, description]))
    owned = set(user_skills)
    matched = [skill for skill in detected if skill in owned]
    missing = [skill for skill in detected if skill not in owned][:MAX_MISSING_SKILLS]
    score = int(round(100.0 * len(matched) / len(detected))) if detected else 0

    if detected:
        explanation = (
            f"Matches {len(matched)} of {len(detected)} detected skills"
            + (f" ({', '.join(matched)})" if matched else "")
            + (
                f". Skills to explore: {', '.join(missing)}."
                if missing
                else ". No detected skill is missing from your profile."
            )
        )
    else:
        explanation = (
            "No curated skills were detected in the listing text; the role is "
            "shown for discovery only."
        )

    salary_raw = raw.get("salaryMin"), raw.get("salaryMax")
    salary = None
    if any(value is not None for value in salary_raw):
        salary = OpportunitySalary(
            minimum=salary_raw[0] if isinstance(salary_raw[0], (int, float)) else None,
            maximum=salary_raw[1] if isinstance(salary_raw[1], (int, float)) else None,
            currency=raw.get("salaryCurrency") or None,
            period=raw.get("salaryPeriod") or None,
        )

    location = _clean_text(raw.get("jobGeo"), limit=160) or "Remote"
    return {
        "id": job_id,
        "title": title,
        "company": company,
        "location": location,
        "remote": True,
        "employment_types": _clean_list(raw.get("jobType"), limit=60),
        "level": _clean_text(raw.get("jobLevel"), limit=60) or None,
        "industries": _clean_list(raw.get("jobIndustry"), limit=80),
        "url": url,
        "excerpt": excerpt,
        "salary": salary.model_dump() if salary else None,
        "published_at": _iso_or_none(raw.get("pubDate")),
        "expires_at": _iso_or_none(raw.get("expiryDate")),
        "detected_skills": detected,
        "matched_skills": matched,
        "missing_skills": missing,
        "match_score": score,
        "match_explanation": explanation,
    }


def _request_params(
    *,
    query: Optional[str],
    geo: Optional[str],
    industry: Optional[str],
    level: Optional[str],
    employment_type: Optional[str],
    count: int,
) -> Dict[str, Any]:
    params: Dict[str, Any] = {"count": count}
    if query:
        params["tag"] = query
        params["order"] = "match"
    if geo:
        params["geo"] = geo
    if industry:
        params["industry"] = industry
    if level:
        params["level"] = level
    if employment_type:
        params["type"] = employment_type
    return params


def fetch_jobicy(
    params: Dict[str, Any],
    *,
    client: Optional[httpx.Client] = None,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> ProviderResult:
    """Fetch and validate the Jobicy feed. Never raises provider errors."""
    owns_client = client is None
    http = client or httpx.Client(
        timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        response = http.get(JOBICY_API_URL, params=params)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or payload.get("success") is False:
            raise ProviderError("provider_error")
        jobs = payload.get("jobs")
        if not isinstance(jobs, list):
            raise ProviderError("invalid_response")
        return ProviderResult(
            available=True,
            jobs=jobs,
            last_update=payload.get("lastUpdate") or None,
        )
    except httpx.TimeoutException:
        logger.warning("Jobicy request timed out")
        return ProviderResult(available=False, jobs=[], error="timeout")
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        logger.warning("Jobicy request failed with HTTP %s", status_code)
        return ProviderResult(available=False, jobs=[], error=f"http_{status_code}")
    except httpx.RequestError:
        logger.warning("Jobicy request failed at the network layer")
        return ProviderResult(available=False, jobs=[], error="network_error")
    except (ValueError, ProviderError) as exc:
        code = exc.code if isinstance(exc, ProviderError) else "invalid_response"
        logger.warning("Jobicy returned an unusable response (%s)", code)
        return ProviderResult(available=False, jobs=[], error=code)
    except Exception:  # pragma: no cover - defensive boundary around provider data
        logger.exception("Unexpected Jobicy integration failure")
        return ProviderResult(available=False, jobs=[], error="unexpected_error")
    finally:
        if owns_client:
            http.close()


def search_opportunities(
    db: Session,
    user: User,
    *,
    query: Optional[str] = None,
    geo: Optional[str] = None,
    industry: Optional[str] = None,
    level: Optional[str] = None,
    employment_type: Optional[str] = None,
    limit: int = 6,
    client: Optional[httpx.Client] = None,
) -> OpportunitySearchResponse:
    """Returns live remote listings with skill-overlap evidence.

    Provider failures return ``available=False`` (HTTP 200) instead of breaking
    the career page. A stale cached page is preferred when the provider is
    temporarily unavailable, clearly marked with ``stale=True``.
    """
    limit = max(1, min(int(limit), 20))
    count = min(MAX_JOBS_PER_FETCH, max(20, limit * 4))
    normalized_query = (query or "").strip() or None
    normalized_geo = (geo or "").strip() or None
    normalized_industry = (industry or "").strip() or None
    normalized_level = (level or "").strip() or None
    normalized_type = (employment_type or "").strip() or None

    key = _cache_key(
        query=normalized_query,
        geo=normalized_geo,
        industry=normalized_industry,
        level=normalized_level,
        employment_type=normalized_type,
        count=count,
    )
    now = datetime.now(timezone.utc)
    cached, fresh = _cache_get(key, now=now)

    if cached is not None and fresh:
        return _build_response(
            cached.jobs,
            fetched_at=cached.fetched_at,
            cached=True,
            stale=False,
            limit=limit,
            query=normalized_query,
            geo=normalized_geo,
            industry=normalized_industry,
            level=normalized_level,
            employment_type=normalized_type,
            db=db,
            user=user,
        )

    result = fetch_jobicy(
        _request_params(
            query=normalized_query,
            geo=normalized_geo,
            industry=normalized_industry,
            level=normalized_level,
            employment_type=normalized_type,
            count=count,
        ),
        client=client,
    )

    if result.available:
        entry = CacheEntry(
            fetched_at=now,
            jobs=result.jobs,
            last_update=result.last_update,
        )
        _cache_put(key, entry)
        return _build_response(
            result.jobs,
            fetched_at=now,
            cached=False,
            stale=False,
            limit=limit,
            query=normalized_query,
            geo=normalized_geo,
            industry=normalized_industry,
            level=normalized_level,
            employment_type=normalized_type,
            db=db,
            user=user,
        )

    if cached is not None:
        response = _build_response(
            cached.jobs,
            fetched_at=cached.fetched_at,
            cached=True,
            stale=True,
            limit=limit,
            query=normalized_query,
            geo=normalized_geo,
            industry=normalized_industry,
            level=normalized_level,
            employment_type=normalized_type,
            db=db,
            user=user,
        )
        response.notice = (
            "Jobicy is temporarily unavailable. Showing cached listings fetched "
            f"at {cached.fetched_at.isoformat()}; verify each listing before applying."
        )
        return response

    return OpportunitySearchResponse(
        available=False,
        stale=False,
        cached=False,
        fetched_at=None,
        returned_count=0,
        items=[],
        notice=(
            "Live remote-listing data is temporarily unavailable. Please try "
            "again shortly or browse Jobicy directly."
        ),
        filters=_filters_payload(
            query=normalized_query,
            geo=normalized_geo,
            industry=normalized_industry,
            level=normalized_level,
            employment_type=normalized_type,
        ),
        methodology=(
            "Live remote-listing search through Jobicy's public API. The "
            "provider could not be reached for this request; no listings are "
            "invented or substituted."
        ),
        disclaimer=DISCLAIMER,
    )


def _filters_payload(
    *,
    query: Optional[str],
    geo: Optional[str],
    industry: Optional[str],
    level: Optional[str],
    employment_type: Optional[str],
) -> Dict[str, Any]:
    return {
        "query": query,
        "geo": geo,
        "industry": industry,
        "level": level,
        "employment_type": employment_type,
        "remote_only": True,
    }


def _build_response(
    jobs: List[Dict[str, Any]],
    *,
    fetched_at: datetime,
    cached: bool,
    stale: bool,
    limit: int,
    query: Optional[str],
    geo: Optional[str],
    industry: Optional[str],
    level: Optional[str],
    employment_type: Optional[str],
    db: Session,
    user: User,
) -> OpportunitySearchResponse:
    user_skills = _user_skill_set(db, user)
    normalized: List[Dict[str, Any]] = []
    for raw in jobs:
        item = _normalize_job(raw, user_skills=user_skills)
        if item is not None:
            normalized.append(item)

    normalized.sort(
        key=lambda item: (
            -item["match_score"],
            -(int(item["id"]) if str(item["id"]).isdigit() else 0),
        )
    )
    # Keep a larger candidate pool than the requested page so skill overlap can
    # re-rank listings, then return at most ``limit``.
    selected = normalized[:limit]
    items = [OpportunityItem(**item) for item in selected]
    notice = None
    if not items and not normalized:
        notice = (
            "No live remote listings matched these filters. Try a broader role "
            "keyword or remove the location/industry filters."
        )

    return OpportunitySearchResponse(
        available=True,
        stale=stale,
        cached=cached,
        fetched_at=fetched_at,
        returned_count=len(items),
        items=items,
        notice=notice,
        filters=_filters_payload(
            query=query,
            geo=geo,
            industry=industry,
            level=level,
            employment_type=employment_type,
        ),
        methodology=(
            "Live remote-listing search through Jobicy's public API. Skills are "
            "detected with CareerGraph AI's curated taxonomy; match_score is the "
            "share of detected job skills already on the student's profile, used "
            "only to order results."
        ),
        disclaimer=DISCLAIMER,
    )
