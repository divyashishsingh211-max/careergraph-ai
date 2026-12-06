"""
Download a reproducible subset of real O*NET IT occupations.

The recommender uses this snapshot for a *lexical similarity baseline*: it
compares resume/profile text with O*NET occupation descriptions, task
statements, reported job titles and software-skill examples. It is not a
machine-learning model and does not produce a probability of employment.

Data source: O*NET 31.0 Database, U.S. Department of Labor, Employment and
Training Administration (USDOL/ETA), licensed under CC BY 4.0.

Usage (from backend/):
    python scripts/import_onet_it_occupations.py
    python scripts/import_onet_it_occupations.py --check

Network access is only needed when refreshing the snapshot. ``--check``
validates the checked-in file without making HTTP requests.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ONET_VERSION = "31.0"
BASE_URL = f"https://www.onetcenter.org/dl_files/database/db_31_0_csv/"
OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "data"
    / "onet_it_occupations.json"
)

# Computer occupations (15-12xx) plus computer/information systems managers.
IT_PREFIXES = ("15-12", "11-3021")
# This catch-all occupation has no rated tasks or software skills in 31.0.
EXCLUDED_CODES = {"15-1299.00"}

MAX_REPORTED_TITLES = 30
MAX_JOB_TITLES = 150
MAX_SOFTWARE_SKILLS = 400

ATTRIBUTION = (
    "This product uses the O*NET 31.0 Database by the U.S. Department of "
    "Labor, Employment and Training Administration (USDOL/ETA). Used under "
    "the CC BY 4.0 license. O*NET is a trademark of USDOL/ETA. CareerGraph AI "
    "has selected and reorganised a subset of the data; the original database "
    "is available at https://www.onetcenter.org/database.html."
)


def _fetch_csv(filename: str) -> list[dict[str, str]]:
    request = urllib.request.Request(
        BASE_URL + filename,
        headers={
            "Accept": "text/csv",
            "User-Agent": "CareerGraph-AI/0.1 O*NET-import",
        },
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        text = response.read().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def _clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _dedupe(values: list[str], limit: int | None = None) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = value.casefold()
        if not value or key in seen:
            continue
        seen.add(key)
        result.append(value)
        if limit is not None and len(result) >= limit:
            break
    return result


def _is_it_code(code: str) -> bool:
    return code.startswith(IT_PREFIXES) and code not in EXCLUDED_CODES


def build_snapshot() -> dict[str, Any]:
    occupations_rows = _fetch_csv("occupation_data.csv")
    task_rows = _fetch_csv("task_statements.csv")
    title_rows = _fetch_csv("sample_of_reported_titles.csv")
    job_title_rows = _fetch_csv("job_titles.csv")
    software_rows = _fetch_csv("software_skills.csv")

    occupations: dict[str, dict[str, Any]] = {}
    for row in occupations_rows:
        code = _clean(row.get("O*NET-SOC Code"))
        if not _is_it_code(code):
            continue
        occupations[code] = {
            "code": code,
            "title": _clean(row.get("Title")),
            "description": _clean(row.get("Description")),
            "reported_titles": [],
            "job_titles": [],
            "tasks": [],
            "software_skills": [],
        }

    for row in task_rows:
        code = _clean(row.get("O*NET-SOC Code"))
        if code in occupations:
            occupations[code]["tasks"].append(_clean(row.get("Task")))

    for row in title_rows:
        code = _clean(row.get("O*NET-SOC Code"))
        if code in occupations:
            occupations[code]["reported_titles"].append(
                _clean(row.get("Reported Job Title"))
            )

    for row in job_title_rows:
        code = _clean(row.get("O*NET-SOC Code"))
        if code in occupations:
            title = _clean(row.get("Short Title")) or _clean(row.get("Job Title"))
            occupations[code]["job_titles"].append(title)

    seen_skills: dict[str, set[tuple[str, str]]] = {
        code: set() for code in occupations
    }
    for row in software_rows:
        code = _clean(row.get("O*NET-SOC Code"))
        if code not in occupations:
            continue
        example = _clean(row.get("Workplace Example"))
        element = _clean(row.get("Element Name"))
        key = (example.casefold(), element.casefold())
        if not example or key in seen_skills[code]:
            continue
        if len(occupations[code]["software_skills"]) >= MAX_SOFTWARE_SKILLS:
            continue
        seen_skills[code].add(key)
        occupations[code]["software_skills"].append(
            {
                "example": example,
                "element": element,
                "hot_technology": _clean(row.get("Hot Technology")) == "Y",
                "in_demand": _clean(row.get("In Demand")) == "Y",
            }
        )

    cleaned: list[dict[str, Any]] = []
    for code in sorted(occupations):
        item = occupations[code]
        item["reported_titles"] = _dedupe(
            item["reported_titles"], MAX_REPORTED_TITLES
        )
        item["job_titles"] = _dedupe(item["job_titles"], MAX_JOB_TITLES)
        item["tasks"] = _dedupe(item["tasks"])
        if not item["description"]:
            raise RuntimeError(f"{code}: missing occupation description")
        if not item["tasks"]:
            raise RuntimeError(f"{code}: no task statements")
        if not item["software_skills"]:
            raise RuntimeError(f"{code}: no software skills")
        item["software_skill_count"] = len(item["software_skills"])
        item["hot_technology_count"] = sum(
            1 for skill in item["software_skills"] if skill["hot_technology"]
        )
        cleaned.append(item)

    if len(cleaned) < 20:
        raise RuntimeError(f"expected at least 20 IT occupations, got {len(cleaned)}")

    return {
        "dataset": "O*NET",
        "version": ONET_VERSION,
        "language": "en",
        "source_url": "https://www.onetcenter.org/database.html",
        "csv_base_url": BASE_URL,
        "license": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "attribution": ATTRIBUTION,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "selection": (
            "O*NET-SOC occupations beginning 15-12 (computer occupations) "
            "plus 11-3021 (computer and information systems managers)."
        ),
        "occupation_count": len(cleaned),
        "occupations": cleaned,
    }


def validate_snapshot(snapshot: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    occupations = snapshot.get("occupations")
    if not isinstance(occupations, list) or not occupations:
        return ["snapshot has no occupations"]

    required_meta = ("dataset", "version", "source_url", "license", "attribution")
    for field in required_meta:
        if not str(snapshot.get(field) or "").strip():
            problems.append(f"metadata: missing {field}")
    if snapshot.get("dataset") != "O*NET":
        problems.append("metadata: dataset must be O*NET")
    if "CC BY 4.0" not in str(snapshot.get("license") or ""):
        problems.append("metadata: licence must be CC BY 4.0")
    if "O*NET" not in str(snapshot.get("attribution") or ""):
        problems.append("metadata: attribution must credit O*NET")

    codes: set[str] = set()
    for index, item in enumerate(occupations):
        label = f"occupation[{index}]"
        code = str(item.get("code") or "")
        if not re.fullmatch(r"\d{2}-\d{4}\.\d{2}", code):
            problems.append(f"{label}: invalid O*NET-SOC code {code!r}")
        if code in codes:
            problems.append(f"{label}: duplicate code {code}")
        codes.add(code)
        if not _is_it_code(code):
            problems.append(f"{label}: unexpected occupation code {code}")
        for field in ("title", "description"):
            if not str(item.get(field) or "").strip():
                problems.append(f"{label}: missing {field}")
        if not item.get("tasks"):
            problems.append(f"{label}: no task statements")
        if not item.get("job_titles"):
            problems.append(f"{label}: no job titles")
        if not item.get("software_skills"):
            problems.append(f"{label}: no software skills")
        for skill in item.get("software_skills") or []:
            if not str(skill.get("example") or "").strip():
                problems.append(f"{label}: software skill without an example")
            if not str(skill.get("element") or "").strip():
                problems.append(f"{label}: software skill without an element")
            if not isinstance(skill.get("hot_technology"), bool):
                problems.append(f"{label}: hot_technology must be boolean")
    if len(occupations) < 20:
        problems.append(f"expected at least 20 occupations, got {len(occupations)}")
    if "15-1252.00" not in codes:
        problems.append("missing Software Developers (15-1252.00)")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate the checked-in snapshot without network access",
    )
    args = parser.parse_args()

    if args.check:
        if not OUTPUT.exists():
            print(f"missing snapshot: {OUTPUT}", file=sys.stderr)
            return 1
        snapshot = json.loads(OUTPUT.read_text(encoding="utf-8"))
    else:
        snapshot = build_snapshot()
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    problems = validate_snapshot(snapshot)
    if problems:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        return 1
    print(
        f"O*NET {snapshot['version']}: {len(snapshot['occupations'])} IT "
        f"occupations, "
        f"{sum(len(o['software_skills']) for o in snapshot['occupations'])} "
        f"software-skill rows -> {OUTPUT}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
