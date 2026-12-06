"""
Download a reproducible subset of real ESCO occupations and skills.

The app's deterministic readiness catalog is intentionally curated and remains
separate. This snapshot is reference data for occupation discovery and the
similarity-based recommender. Every record keeps its genuine ESCO URI/code.

Usage (from backend/):
    python scripts/import_esco_occupations.py
    python scripts/import_esco_occupations.py --check

Requires network access only when refreshing the snapshot. ``--check`` validates
the checked-in file without making HTTP requests.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ESCO_VERSION = "1.2.1"
ESCO_API = "https://ec.europa.eu/esco/api/resource/occupation"
OUTPUT = Path(__file__).resolve().parents[1] / "app" / "data" / "esco_occupations.json"

# Real ESCO occupation URIs selected for IT/technology career discovery.
OCCUPATION_URIS = [
    "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1",  # software developer
    "http://data.europa.eu/esco/occupation/c40a2919-48a9-40ea-b506-1f34f693496d",  # web developer
    "http://data.europa.eu/esco/occupation/866c7813-2c03-47d7-9bdc-192cfbace57c",  # user interface developer
    "http://data.europa.eu/esco/occupation/96e20037-0a25-4bf6-a25e-808d1605d890",  # user interface designer
    "http://data.europa.eu/esco/occupation/8c57af09-719c-42b3-be40-6ed4946236cc",  # database administrator
    "http://data.europa.eu/esco/occupation/8d9ec84d-cf2d-4179-87bc-335cda54a427",  # database designer
    "http://data.europa.eu/esco/occupation/b11e1742-5e28-4270-b081-b0193d85ee7d",  # database developer
    "http://data.europa.eu/esco/occupation/258e46f9-0075-4a2e-adae-1ff0477e0f30",  # data scientist
    "http://data.europa.eu/esco/occupation/d3edb8f8-3a06-47a0-8fb9-9b212c006aa2",  # data analyst
    "http://data.europa.eu/esco/occupation/35553663-deab-4d9a-bf22-15c1625d28e8",  # ICT intelligent systems designer
    "http://data.europa.eu/esco/occupation/812c217d-32b7-4f6a-9faf-993d3577ac7f",  # knowledge engineer
    "http://data.europa.eu/esco/occupation/7754d570-9519-48c2-b1c9-8e165f8bca0f",  # ICT security manager
    "http://data.europa.eu/esco/occupation/cf2b03cd-feb7-4f47-90f6-ff1ed6016d3d",  # ICT network engineer
    "http://data.europa.eu/esco/occupation/9e2e6e1e-363b-4e1b-a673-7bc0f7343300",  # ICT system administrator
    "http://data.europa.eu/esco/occupation/81480b40-a318-47f3-9b2c-56b69ed67d95",  # ICT network administrator
    "http://data.europa.eu/esco/occupation/8b6388a4-4904-471b-9331-d3b1211f5525",  # ICT project manager
    "http://data.europa.eu/esco/occupation/106f79e4-6264-45f1-9e7a-297435cd684b",  # software tester
    "http://data.europa.eu/esco/occupation/2ed56c3f-61d6-4f7e-9ef8-8849eb102e4c",  # mobile application developer
    "http://data.europa.eu/esco/occupation/9ebaf3f0-0be0-47b7-b2b1-b3b04130fa81",  # digital games developer
    "http://data.europa.eu/esco/occupation/57af9090-55b4-4911-b2d0-86db01c00b02",  # embedded systems software developer
    "http://data.europa.eu/esco/occupation/a6a0b60f-08da-4faa-bf54-942987efb471",  # ICT system analyst
    "http://data.europa.eu/esco/occupation/0ce5a9f4-e00a-4bbe-b255-3c63407167a4",  # ICT security consultant
    "http://data.europa.eu/esco/occupation/f0ca39a8-1e30-487c-95f9-ef2d5e734adc",  # ICT operations manager
    "http://data.europa.eu/esco/occupation/e1c72b5f-4c5c-487c-a6df-e84b64a51dae",  # ICT system architect
    "http://data.europa.eu/esco/occupation/2bef94db-0088-4507-982a-2ca717529adb",  # enterprise architect
    "http://data.europa.eu/esco/occupation/1562c7a3-c7d9-419d-b9b6-db26610bcf84",  # data warehouse designer
    "http://data.europa.eu/esco/occupation/aaeec9a7-dc57-4485-890c-86b3eef735f9",  # ICT help desk agent
    "http://data.europa.eu/esco/occupation/04ba4d6c-957d-417f-bf63-5b9e015a9f86",  # software analyst
    "http://data.europa.eu/esco/occupation/faed411a-f920-4100-86a8-b877928b429c",  # user experience analyst
    "http://data.europa.eu/esco/occupation/551a6797-3ca9-41fc-9dca-9a982a8fd8a6",  # robotics engineer
]


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "occupation"


def _fetch_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "CareerGraph-AI/0.1 ESCO-import",
        },
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        return json.load(response)


def _skill_list(links: list[dict[str, Any]] | None) -> list[dict[str, str]]:
    skills: list[dict[str, str]] = []
    seen: set[str] = set()
    for link in links or []:
        uri = str(link.get("uri") or "").strip()
        name = str(link.get("title") or "").strip()
        if not uri or not name or uri in seen:
            continue
        seen.add(uri)
        skill_type = str(link.get("skillType") or "").rsplit("/", 1)[-1] or "skill"
        skills.append({"uri": uri, "name": name, "type": skill_type})
    return skills


def _english_description(data: dict[str, Any]) -> str:
    description = data.get("description") or {}
    entry = description.get("en") or description.get("en-us") or {}
    return str(entry.get("literal") or "").strip()


def _english_aliases(data: dict[str, Any]) -> list[str]:
    alternatives = data.get("alternativeLabel") or {}
    labels = alternatives.get("en") or []
    if isinstance(labels, str):
        labels = [labels]
    # Keep the snapshot compact and avoid duplicate surface forms.
    cleaned = []
    seen = set()
    for label in labels:
        value = str(label).strip()
        key = value.lower()
        if value and key not in seen:
            seen.add(key)
            cleaned.append(value)
        if len(cleaned) >= 12:
            break
    return cleaned


def build_snapshot() -> dict[str, Any]:
    occupations = []
    seen_keys: set[str] = set()
    for uri in OCCUPATION_URIS:
        url = f"{ESCO_API}?{urllib.parse.urlencode({'uri': uri, 'language': 'en'})}"
        data = _fetch_json(url)
        title = str(data.get("title") or "").strip()
        if not title:
            raise RuntimeError(f"ESCO returned no title for {uri}")

        key = _slug(title)
        if key in seen_keys:
            key = f"{key}-{str(data.get('code') or 'occupation')}"
        seen_keys.add(key)

        links = data.get("_links") or {}
        essential = _skill_list(links.get("hasEssentialSkill"))
        optional = _skill_list(links.get("hasOptionalSkill"))
        essential_uris = {item["uri"] for item in essential}
        optional = [item for item in optional if item["uri"] not in essential_uris]

        occupations.append(
            {
                "key": key,
                "uri": str(data.get("uri") or uri),
                "code": str(data.get("code") or ""),
                "name": title,
                "description": _english_description(data),
                "aliases": _english_aliases(data),
                "essential_skills": essential,
                "optional_skills": optional,
            }
        )
        time.sleep(0.2)

    occupations.sort(key=lambda item: item["name"].lower())
    return {
        "dataset": "ESCO",
        "version": ESCO_VERSION,
        "language": "en",
        "source_url": "https://esco.ec.europa.eu/",
        "api_url": "https://ec.europa.eu/esco/api/",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "licence_note": (
            "European Commission ESCO reference data, downloaded free of charge. "
            "The ESCO API software is EUPL 1.2. Retain attribution and review the "
            "current ESCO terms before redistribution."
        ),
        "occupation_count": len(occupations),
        "occupations": occupations,
    }


def validate_snapshot(snapshot: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    occupations = snapshot.get("occupations")
    if not isinstance(occupations, list) or not occupations:
        return ["snapshot has no occupations"]

    keys: set[str] = set()
    uris: set[str] = set()
    for index, item in enumerate(occupations):
        label = f"occupation[{index}]"
        for field in ("key", "uri", "code", "name", "description"):
            if not str(item.get(field) or "").strip():
                problems.append(f"{label}: missing {field}")
        key = str(item.get("key") or "")
        uri = str(item.get("uri") or "")
        if key in keys:
            problems.append(f"{label}: duplicate key {key}")
        if uri in uris:
            problems.append(f"{label}: duplicate URI {uri}")
        keys.add(key)
        uris.add(uri)
        if not str(uri).startswith("http://data.europa.eu/esco/occupation/"):
            problems.append(f"{label}: not an ESCO occupation URI")
        if not str(item.get("code") or "").strip():
            problems.append(f"{label}: missing ESCO code")
        essential = item.get("essential_skills") or []
        if not essential:
            problems.append(f"{label}: no essential skills")
        for skill in essential + (item.get("optional_skills") or []):
            if not str(skill.get("uri") or "").startswith("http://data.europa.eu/esco/skill/"):
                problems.append(f"{label}: invalid skill URI {skill.get('uri')}")
            if not str(skill.get("name") or "").strip():
                problems.append(f"{label}: skill without a name")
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
        f"ESCO {snapshot['version']}: {len(snapshot['occupations'])} occupations, "
        f"{sum(len(o['essential_skills']) for o in snapshot['occupations'])} essential "
        f"skill links -> {OUTPUT}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
