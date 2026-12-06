"""Integrity checks for the imported ESCO and O*NET snapshots."""

import json
import subprocess
import sys
from pathlib import Path

from app.data import esco, onet

BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_esco_snapshot_is_structurally_valid():
    assert esco.validate_snapshot() == []
    info = esco.metadata()
    assert info["dataset"] == "ESCO"
    assert info["version"]
    assert info["occupation_count"] == len(esco.list_occupations())
    assert "europa.eu" in info["source_url"]
    assert info["licence_note"]


def test_esco_records_keep_real_identifiers_and_skills():
    occupations = esco.list_occupations()
    assert len(occupations) == 30
    software = esco.get_occupation("software developer")
    assert software is not None
    assert software["uri"].startswith("http://data.europa.eu/esco/occupation/")
    assert software["code"]
    assert software["essential_skills"]
    for skill in software["essential_skills"]:
        assert skill["uri"].startswith("http://data.europa.eu/esco/skill/")
        assert skill["name"].strip()


def test_esco_lookup_by_code_and_uri():
    occupation = esco.get_occupation("software developer")
    assert esco.get_occupation(occupation["code"])["key"] == occupation["key"]
    assert esco.get_occupation(occupation["uri"])["key"] == occupation["key"]
    assert esco.get_occupation("not-a-real-occupation") is None


def test_onet_snapshot_is_structurally_valid():
    assert onet.validate_snapshot() == []
    info = onet.metadata()
    assert info["dataset"] == "O*NET"
    assert info["version"] == "31.0"
    assert "CC BY 4.0" in info["license"]
    assert "USDOL/ETA" in info["attribution"]
    assert len(onet.list_occupations()) == 28


def test_onet_records_keep_real_codes_and_source_data():
    software = onet.get_occupation("15-1252.00")
    assert software is not None
    assert software["title"] == "Software Developers"
    assert software["tasks"]
    assert software["software_skills"]
    assert software["description"]
    examples = {item["example"] for item in software["software_skills"]}
    assert any("Python" in example for example in examples)
    assert any(
        item["hot_technology"] for item in software["software_skills"]
    )
    assert onet.get_occupation("00-0000.00") is None


def test_esco_import_check_passes_offline():
    result = subprocess.run(
        [sys.executable, "scripts/import_esco_occupations.py", "--check"],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "30 occupations" in result.stdout


def test_onet_import_check_passes_offline():
    result = subprocess.run(
        [sys.executable, "scripts/import_onet_it_occupations.py", "--check"],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "28 IT occupations" in result.stdout


def test_snapshots_do_not_contain_placeholder_identifiers():
    for path in (
        BACKEND_DIR / "app" / "data" / "esco_occupations.json",
        BACKEND_DIR / "app" / "data" / "onet_it_occupations.json",
    ):
        text = path.read_text(encoding="utf-8")
        assert "example.com" not in text
        assert "TODO" not in text
        assert "placeholder" not in text.casefold()
        payload = json.loads(text)
        assert payload["occupations"]
