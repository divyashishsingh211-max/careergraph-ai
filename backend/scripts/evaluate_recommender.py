"""Reproducible retrieval evaluation for the occupation recommender.

What this measures
------------------
1. **Curated role-query check** — seven role queries written from the project's
   occupation profiles are run through the real TF-IDF index. A query is a hit
   when at least one expected O*NET-SOC code appears in the top 5. The expected
   codes are a transparent, manually curated mapping; different analysts could
   reasonably choose different codes.
2. **Software-only self-retrieval** — for each O*NET occupation, a query is
   built only from its software-skill examples and the full occupation document
   is searched. This checks that the index and weighting are internally
   consistent. It is **not** an accuracy estimate for real resumes: the query
   terms also occur in the indexed document.

Neither check is a trained-model benchmark, a hiring prediction, or evidence
that the recommender is suitable for automated decision-making.

Usage
-----
    python scripts/evaluate_recommender.py
    python scripts/evaluate_recommender.py --json
    python scripts/evaluate_recommender.py --check

``--check`` exits 1 if the curated top-5 hit rate is below 5/7 or software-only
top-5 self-retrieval is below 0.90. These floors guard against index
regressions; they are not quality claims.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List

# Allow ``python scripts/evaluate_recommender.py`` from the backend directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data.onet import load_snapshot, metadata  # noqa: E402
from app.services.occupation_recommender import (  # noqa: E402
    METHODOLOGY,
    recommend_from_text,
)

#: Query -> O*NET-SOC codes that a human would accept as relevant.
#: This mapping is deliberately small, public and easy to challenge.
CURATED_QUERIES: Dict[str, List[str]] = {
    "Frontend Developer": [
        "15-1254.00",  # Web Developers
        "15-1255.00",  # Web and Digital Interface Designers
    ],
    "Backend Developer": [
        "15-1252.00",  # Software Developers
        "15-1299.08",  # Computer Systems Engineers/Architects
    ],
    "Full Stack Developer": [
        "15-1252.00",
        "15-1254.00",
    ],
    "Data Analyst": [
        "15-1243.01",  # Data Warehousing Specialists
        "15-1211.00",  # Computer Systems Analysts
        "15-1242.00",  # Database Administrators
    ],
    "ML Engineer": [
        "15-1221.00",  # Computer and Information Research Scientists
        "15-1252.00",
    ],
    "Cloud / DevOps Engineer": [
        "15-1244.00",  # Network and Computer Systems Administrators
        "15-1299.08",
        "15-1241.00",  # Computer Network Architects
    ],
    "Cybersecurity Analyst": [
        "15-1212.00",  # Information Security Analysts
        "15-1299.04",  # Penetration Testers
        "15-1299.05",  # Information Security Engineers
    ],
}

CURATED_QUERY_TEXT: Dict[str, str] = {
    "Frontend Developer": "JavaScript TypeScript React HTML CSS REST APIs Git",
    "Backend Developer": (
        "Python SQL PostgreSQL REST APIs Docker Linux Git microservices "
        "object-oriented programming unit testing"
    ),
    "Full Stack Developer": (
        "JavaScript TypeScript React Node.js HTML CSS SQL REST APIs Git"
    ),
    "Data Analyst": (
        "SQL Python Pandas NumPy statistics data visualization PostgreSQL"
    ),
    "ML Engineer": (
        "Python PyTorch TensorFlow scikit-learn machine learning deep learning "
        "NumPy Pandas statistics"
    ),
    "Cloud / DevOps Engineer": (
        "Linux Docker Kubernetes CI/CD AWS Terraform shell bash Git networking"
    ),
    "Cybersecurity Analyst": (
        "networking Linux cryptography penetration testing Python shell bash Git"
    ),
}


def evaluate_curated_queries(limit: int = 5) -> Dict[str, Any]:
    cases: List[Dict[str, Any]] = []
    reciprocal_ranks: List[float] = []
    top1 = top3 = top5 = 0
    for role, expected in CURATED_QUERIES.items():
        recommendations = recommend_from_text(
            CURATED_QUERY_TEXT[role], limit=limit
        )
        codes = [item["code"] for item in recommendations]
        ranks = [codes.index(code) + 1 for code in expected if code in codes]
        best_rank = min(ranks) if ranks else None
        if best_rank is not None:
            reciprocal_ranks.append(1.0 / best_rank)
            if best_rank <= 5:
                top5 += 1
            if best_rank <= 3:
                top3 += 1
            if best_rank == 1:
                top1 += 1
        else:
            reciprocal_ranks.append(0.0)
        cases.append(
            {
                "role": role,
                "expected_codes": expected,
                "top_codes": codes,
                "top_titles": [item["title"] for item in recommendations],
                "best_expected_rank": best_rank,
            }
        )
    total = len(CURATED_QUERIES)
    return {
        "query_count": total,
        "top1_hits": top1,
        "top3_hits": top3,
        "top5_hits": top5,
        "mrr": round(statistics.fmean(reciprocal_ranks), 4)
        if reciprocal_ranks
        else 0.0,
        "cases": cases,
    }


def evaluate_self_retrieval(limit: int = 5) -> Dict[str, Any]:
    snapshot = load_snapshot()
    reciprocal_ranks: List[float] = []
    top1 = top3 = top5 = 0
    skipped: List[str] = []
    for occupation in snapshot["occupations"]:
        examples = [
            item.get("example", "")
            for item in occupation.get("software_skills") or []
            if item.get("example")
        ]
        if not examples:
            skipped.append(occupation["code"])
            continue
        query = " ".join(examples)
        recommendations = recommend_from_text(query, limit=limit)
        codes = [item["code"] for item in recommendations]
        code = occupation["code"]
        rank = codes.index(code) + 1 if code in codes else None
        if rank is not None:
            reciprocal_ranks.append(1.0 / rank)
            top5 += 1
            if rank <= 3:
                top3 += 1
            if rank == 1:
                top1 += 1
        else:
            reciprocal_ranks.append(0.0)
    evaluated = len(reciprocal_ranks)
    return {
        "occupation_count": len(snapshot["occupations"]),
        "evaluated_count": evaluated,
        "skipped_codes": skipped,
        "top1_hits": top1,
        "top3_hits": top3,
        "top5_hits": top5,
        "top1_rate": round(top1 / evaluated, 4) if evaluated else 0.0,
        "top3_rate": round(top3 / evaluated, 4) if evaluated else 0.0,
        "top5_rate": round(top5 / evaluated, 4) if evaluated else 0.0,
        "mrr": round(statistics.fmean(reciprocal_ranks), 4)
        if reciprocal_ranks
        else 0.0,
    }


def evaluate() -> Dict[str, Any]:
    info = metadata()
    return {
        "dataset": info["dataset"],
        "dataset_version": info["version"],
        "license": info["license"],
        "methodology": METHODOLOGY,
        "curated_role_queries": evaluate_curated_queries(),
        "software_only_self_retrieval": evaluate_self_retrieval(),
        "interpretation": (
            "The curated role check uses a small, manually chosen expected-code "
            "mapping. The software-only self-retrieval check reuses terms that "
            "also occur in the indexed documents. Neither number estimates "
            "accuracy on real resumes or predicts hiring outcomes."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero when the documented regression floors are missed.",
    )
    args = parser.parse_args()
    report = evaluate()

    if args.check:
        curated = report["curated_role_queries"]
        self_retrieval = report["software_only_self_retrieval"]
        failures = []
        if curated["top5_hits"] < 5:
            failures.append(
                f"curated top-5 hits {curated['top5_hits']}/"
                f"{curated['query_count']} below 5"
            )
        if self_retrieval["top5_rate"] < 0.90:
            failures.append(
                f"self-retrieval top-5 rate {self_retrieval['top5_rate']} below 0.90"
            )
        if failures:
            print("CHECK FAILED: " + "; ".join(failures), file=sys.stderr)
            return 1
        print("CHECK PASSED")

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    curated = report["curated_role_queries"]
    self_retrieval = report["software_only_self_retrieval"]
    print(
        f"Dataset: {report['dataset']} {report['dataset_version']} "
        f"({report['license']})"
    )
    print(
        "Curated role queries: "
        f"top-1 {curated['top1_hits']}/{curated['query_count']}, "
        f"top-3 {curated['top3_hits']}/{curated['query_count']}, "
        f"top-5 {curated['top5_hits']}/{curated['query_count']}, "
        f"MRR {curated['mrr']}"
    )
    for case in curated["cases"]:
        rank = case["best_expected_rank"]
        print(
            f"  - {case['role']}: "
            + (f"first relevant at rank {rank}" if rank else "no expected code in top 5")
        )
        print(f"    top: {', '.join(case['top_titles'][:3])}")
    print(
        "Software-only self-retrieval: "
        f"top-1 {self_retrieval['top1_rate']:.0%}, "
        f"top-3 {self_retrieval['top3_rate']:.0%}, "
        f"top-5 {self_retrieval['top5_rate']:.0%}, "
        f"MRR {self_retrieval['mrr']} "
        f"({self_retrieval['evaluated_count']} occupations)"
    )
    print()
    print(report["interpretation"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
