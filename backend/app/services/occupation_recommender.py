"""
Resume-to-occupation recommendation (transparent lexical baseline).

Method
------
A standard TF-IDF cosine similarity between the student's own resume text /
confirmed skills and each O*NET IT occupation. An occupation document is
built from its official title, O*NET job titles, description, task statements
and software-skill examples. Similarity is bounded in [0, 1]; it expresses
lexical overlap only.

This is deliberately **not** a trained model, not a probability of employment
and not a claim that the student is qualified for a role. No resume text
leaves the application, is logged, or is returned in the API response.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.data.onet import load_snapshot, metadata
from app.data.skills_taxonomy import TAXONOMY
from app.models.profile import StudentProfile
from app.models.resume import Resume
from app.models.user import User

MAX_RESUME_CHARS = 20_000
MAX_MATCHED_TERMS = 6
MAX_MATCHED_SOFTWARE = 6

METHODOLOGY = (
    "Transparent lexical baseline: TF-IDF cosine similarity between your own "
    "resume text / confirmed skills and each O*NET IT occupation. Occupation "
    "documents combine the official title, O*NET job titles, description, task "
    "statements and software-skill examples. Similarity is bounded in [0, 1] "
    "and measures word overlap only. It is not a machine-learning prediction, "
    "not a probability of employment, and it does not assess whether you are "
    "qualified for a role."
)

DISCLAIMER = (
    "Recommendations are generated from public O*NET occupation descriptions "
    "and your own profile data. They are exploratory suggestions, not hiring "
    "advice. Always verify role requirements with employers and current job "
    "postings."
)

_STOPWORDS = frozenset(
    """
    a about above across after again against all also am an and any are as at
    be because been before being below between both but by can could did do
    does doing down during each few for from further had has have having he her
    here hers herself him himself his how i if in into is it its itself just me
    more most my myself no nor not now of off on once only or other our ours
    ourselves out over own same she should so some such than that the their
    theirs them themselves then there these they this those through to too
    under until up very was we were what when where which while who whom why
    will with would you your yours yourself yourselves
    able based build building built create creating demonstrated develop
    developed developing education experience project projects skill skills
    used using work working
    """.split()
)

_SPECIAL_TOKENS = {
    "c++": "cplusplus",
    "c#": "csharp",
    ".net": "dotnet",
    "node.js": "nodejs",
    "asp.net": "aspnet",
}

_DISPLAY_TOKENS = {
    "cplusplus": "C++",
    "csharp": "C#",
    "dotnet": ".NET",
    "nodejs": "Node.js",
    "aspnet": "ASP.NET",
}


def _tokenize(text: str) -> List[str]:
    """Lower-cases and tokenises text, preserving common tech spellings."""
    value = str(text or "").lower()
    for surface, replacement in _SPECIAL_TOKENS.items():
        value = value.replace(surface, f" {replacement} ")
    return [
        token
        for token in re.findall(r"[a-z0-9]+", value)
        if len(token) > 1 and token not in _STOPWORDS and not token.isdigit()
    ]


def _tfidf_vector(counter: Counter[str], document_frequency: Counter[str], n_docs: int) -> Dict[str, float]:
    """
    Sublinear TF-IDF with L2 normalisation.

    Standard weighting: tf = 1 + log(count), idf = log((N+1)/(df+1)) + 1.
    """
    weighted: Dict[str, float] = {}
    for term, count in counter.items():
        if term not in document_frequency:
            continue
        idf = math.log((n_docs + 1) / (document_frequency[term] + 1)) + 1
        weighted[term] = (1 + math.log(count)) * idf
    norm = math.sqrt(sum(value * value for value in weighted.values()))
    if norm <= 0:
        return {}
    return {term: value / norm for term, value in weighted.items()}


@lru_cache(maxsize=1)
def _build_index() -> Dict[str, Any]:
    """Builds the cached O*NET document index once per process."""
    snapshot = load_snapshot()
    counters: Dict[str, Counter[str]] = {}
    occupations: Dict[str, Dict[str, Any]] = {}

    for item in snapshot["occupations"]:
        tokens: List[str] = []
        # Titles and role synonyms are the strongest role signal.
        tokens.extend(_tokenize(item["title"]) * 4)
        for title in item.get("job_titles") or []:
            tokens.extend(_tokenize(title) * 2)
        tokens.extend(_tokenize(item["description"]) * 2)
        for task in item.get("tasks") or []:
            tokens.extend(_tokenize(task))
        for skill in item.get("software_skills") or []:
            tokens.extend(_tokenize(skill.get("example") or ""))

        counters[item["code"]] = Counter(tokens)
        occupations[item["code"]] = item

    document_frequency: Counter[str] = Counter()
    for counter in counters.values():
        for term in counter:
            document_frequency[term] += 1

    n_docs = len(counters)
    vectors = {
        code: _tfidf_vector(counter, document_frequency, n_docs)
        for code, counter in counters.items()
    }
    return {
        "occupations": occupations,
        "vectors": vectors,
        "document_frequency": document_frequency,
        "n_docs": n_docs,
    }


def _display_term(term: str) -> str:
    return _DISPLAY_TOKENS.get(term, term)


def _skill_names(raw_skills: Optional[List[Any]]) -> List[str]:
    """Extracts unique skill names from StudentProfile.skills entries."""
    names: List[str] = []
    seen: set[str] = set()
    for item in raw_skills or []:
        if isinstance(item, dict):
            value = item.get("name")
        else:
            value = item
        name = str(value or "").strip()
        if not name:
            continue
        key = name.casefold()
        if key not in seen:
            seen.add(key)
            names.append(name)
    return names


def _skill_forms(name: str) -> List[str]:
    """Returns conservative surface forms for evidence matching."""
    canonical = name.strip()
    forms = {canonical}
    entry = TAXONOMY.get(canonical)
    if entry:
        forms.update(str(alias) for alias in entry.get("aliases", []))
        forms.update(str(alias) for alias in entry.get("case_sensitive_aliases", []))
    return sorted(form for form in forms if form.strip())


def _contains_phrase(example: str, form: str) -> bool:
    """
    Conservative phrase containment on token boundaries.

    Avoids substring false positives such as C in C++ or Java in JavaScript.
    Single-token forms shorter than three characters must equal the whole
    example; this keeps evidence precise.
    """
    example_tokens = _tokenize(example)
    form_tokens = _tokenize(form)
    if not example_tokens or not form_tokens:
        return False
    if len(form_tokens) == 1:
        token = form_tokens[0]
        if len(token) < 3:
            return example_tokens == [token]
        return token in example_tokens
    width = len(form_tokens)
    return any(
        example_tokens[index : index + width] == form_tokens
        for index in range(len(example_tokens) - width + 1)
    )


def _matched_software(
    occupation: Dict[str, Any], skill_names: List[str]
) -> List[Dict[str, Any]]:
    """Finds O*NET software examples that contain one of the user's skills."""
    matches: List[Dict[str, Any]] = []
    seen: set[Tuple[str, str]] = set()
    for skill in skill_names:
        forms = _skill_forms(skill)
        for example in occupation.get("software_skills") or []:
            value = example.get("example") or ""
            key = (skill.casefold(), value.casefold())
            if key in seen:
                continue
            if any(_contains_phrase(value, form) for form in forms):
                seen.add(key)
                matches.append(
                    {
                        "skill": skill,
                        "onet_example": value,
                        "hot_technology": bool(example.get("hot_technology")),
                    }
                )
                break
    matches.sort(
        key=lambda item: (
            not item["hot_technology"],
            item["skill"].casefold(),
            item["onet_example"].casefold(),
        )
    )
    return matches[:MAX_MATCHED_SOFTWARE]


def recommend_from_text(
    text: str, limit: int = 5, skill_names: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """
    Ranks O*NET IT occupations by TF-IDF cosine similarity to ``text``.

    Deterministic: ties are broken by O*NET-SOC code. Returns at most ``limit``
    records with display evidence. No raw query text is returned.
    """
    index = _build_index()
    query_counter = Counter(_tokenize(text))
    if not query_counter:
        return []

    query_vector = _tfidf_vector(
        query_counter, index["document_frequency"], index["n_docs"]
    )
    if not query_vector:
        return []

    scored: List[Tuple[float, str]] = []
    for code, vector in index["vectors"].items():
        similarity = sum(
            weight * vector.get(term, 0.0) for term, weight in query_vector.items()
        )
        if similarity > 0:
            scored.append((similarity, code))

    scored.sort(key=lambda item: (-item[0], item[1]))
    scored = scored[: max(1, int(limit))]

    skills = skill_names or []
    results: List[Dict[str, Any]] = []
    for similarity, code in scored:
        occupation = index["occupations"][code]
        vector = index["vectors"][code]
        contributions = sorted(
            (
                (query_vector[term] * vector.get(term, 0.0), term)
                for term in query_vector
                if vector.get(term, 0.0) > 0
            ),
            reverse=True,
        )
        matched_terms = [
            _display_term(term)
            for _, term in contributions[:MAX_MATCHED_TERMS]
        ]
        software = _matched_software(occupation, skills)
        evidence_parts: List[str] = []
        if matched_terms:
            evidence_parts.append(
                "Shared terms: " + ", ".join(matched_terms[:4]) + "."
            )
        if software:
            evidence_parts.append(
                "O*NET software evidence: "
                + ", ".join(item["onet_example"] for item in software[:3])
                + "."
            )
        if not evidence_parts:
            evidence_parts.append(
                "No shared terms were found; this occupation is listed for "
                "discovery only."
            )
        results.append(
            {
                "code": code,
                "title": occupation["title"],
                "description": occupation["description"],
                "similarity": round(float(similarity), 4),
                "matched_terms": matched_terms,
                "matched_software_skills": software,
                "evidence_summary": " ".join(evidence_parts),
                "onet_url": f"https://www.onetonline.org/link/summary/{code}",
            }
        )
    return results


def _profile_context(
    db: Session, user: User
) -> Tuple[Optional[StudentProfile], List[str], str]:
    """Loads the user's profile and safe query skill names."""
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == user.id)
        .first()
    )
    skills = _skill_names(profile.skills if profile else None)
    target_role = (profile.target_role or "").strip() if profile else ""
    return profile, skills, target_role


def build_user_query(
    db: Session, user: User
) -> Tuple[str, str, Optional[int], List[str]]:
    """
    Builds the private query from the user's latest resume and profile.

    Returns ``(query_text, input_source, resume_id, skill_names)``.
    ``query_text`` is never returned to the client or logged.
    """
    _, skills, target_role = _profile_context(db, user)

    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.created_at.desc(), Resume.id.desc())
        .first()
    )

    parts: List[str] = []
    resume_id: Optional[int] = None
    input_source = "profile_skills"
    if latest_resume and (latest_resume.raw_text or "").strip():
        input_source = "latest_resume"
        resume_id = latest_resume.id
        parts.append(latest_resume.raw_text[:MAX_RESUME_CHARS])

    if target_role:
        # Repeat the target role so it outweighs incidental resume words.
        parts.append((target_role + " ") * 3)

    if skills:
        parts.append(" ".join(skills))
        # Expand canonical skills with conservative aliases (e.g. postgres,
        # golang, k8s) so resume wording and O*NET wording can meet.
        expanded: List[str] = []
        for skill in skills:
            expanded.extend(_skill_forms(skill))
        parts.append(" ".join(expanded))

    # If a resume exists but its text is empty, still use the profile signals.
    return " ".join(parts).strip(), input_source, resume_id, skills


def recommend_for_user(db: Session, user: User, limit: int = 5) -> Dict[str, Any]:
    """Builds the complete API payload for one authenticated student."""
    query_text, input_source, resume_id, skills = build_user_query(db, user)
    recommendations = recommend_from_text(
        query_text, limit=limit, skill_names=skills
    )

    info = metadata()
    return {
        "input_source": input_source,
        "resume_id": resume_id,
        "query_skill_count": len(skills),
        "recommendations": recommendations,
        "dataset": info["dataset"],
        "dataset_version": info["version"],
        "license": info["license"],
        "attribution": info["attribution"],
        "methodology": METHODOLOGY,
        "disclaimer": DISCLAIMER,
    }
