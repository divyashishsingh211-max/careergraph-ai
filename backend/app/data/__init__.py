"""CareerGraph AI reference data.

This package holds the deterministic data sets that power skill extraction
(Phase 3), skill-gap analysis (Phase 4), the skill dependency graph (Phase 5),
occupation discovery (Phase C) and recommendation (Phase D).

Data-source policy
------------------
Every data set is tagged with its ``source``:

``"curated"``
    Authored/edited by the CareerGraph AI team as an internal,
    project-specific taxonomy. It is **not** an official ESCO or O*NET
    export, and no official identifiers are invented or claimed.

``"esco"``
    A real, attributed subset of the European Commission's ESCO reference
    data, imported by ``scripts/import_esco_occupations.py``. Records keep
    their genuine ESCO URIs and codes.

``"onet"``
    A real, attributed subset of the O*NET 31.0 Database (USDOL/ETA),
    imported by ``scripts/import_onet_it_occupations.py``. Records keep their
    genuine O*NET-SOC codes. O*NET data is used under CC BY 4.0.

Imported snapshots must always retain their upstream identifiers,
attribution and version metadata. They must never be relabelled as curated
data or vice versa.
"""

DATA_SOURCE_CURATED = "curated"
DATA_SOURCE_ESCO = "esco"
DATA_SOURCE_ONET = "onet"

__all__ = [
    "DATA_SOURCE_CURATED",
    "DATA_SOURCE_ESCO",
    "DATA_SOURCE_ONET",
]
