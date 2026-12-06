"""Live local API smoke test.

Starts a real uvicorn process against a disposable SQLite database, performs the
core student journey over HTTP, and prints a machine-readable summary. This is
not a deployment test: it runs on localhost without TLS and uses a temporary
database that is deleted afterwards.

Usage (from ``backend/``)::

    python scripts/smoke_api.py
    python scripts/smoke_api.py --skip-live

The live Jobicy call is reported but does not fail the run when the provider is
unavailable; provider outages are expected and are handled by the API.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_health(client: httpx.Client, base_url: str, timeout: float = 30.0) -> Dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            response = client.get(f"{base_url}/health")
            if response.status_code == 200:
                return response.json()
        except Exception as exc:  # server not ready yet
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f"API did not become healthy: {last_error}")


def run(*, skip_live: bool) -> Dict[str, Any]:
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    temp_dir = Path(tempfile.mkdtemp(prefix="careergraph-smoke-"))
    database = temp_dir / "smoke.db"
    env = os.environ.copy()
    env.update(
        {
            "ENVIRONMENT": "development",
            "DEBUG": "false",
            "DATABASE_URL": f"sqlite:///{database.as_posix()}",
            "RATE_LIMIT_ENABLED": "false",
            "SECRET_KEY": "smoke-test-only-secret-not-for-deployment",
        }
    )

    log_path = temp_dir / "server.log"
    log_handle = open(log_path, "w", encoding="utf-8", errors="replace")

    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=BACKEND_DIR,
        env=env,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        text=True,
    )

    summary: Dict[str, Any] = {"base_url": base_url, "checks": {}}
    try:
        with httpx.Client(timeout=20.0) as client:
            summary["checks"]["health"] = _wait_for_health(client, base_url)

            health_headers = client.get(f"{base_url}/health").headers
            summary["checks"]["security_headers"] = {
                key: health_headers.get(key)
                for key in (
                    "X-Content-Type-Options",
                    "X-Frame-Options",
                    "Content-Security-Policy",
                )
            }

            email = f"smoke-{int(time.time())}@example.com"
            password = "Password123!"
            registered = client.post(
                f"{base_url}/auth/register",
                json={
                    "email": email,
                    "full_name": "Smoke Student",
                    "password": password,
                    "role": "student",
                },
            )
            registered.raise_for_status()
            login = client.post(
                f"{base_url}/auth/login",
                json={"email": email, "password": password},
            )
            login.raise_for_status()
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            summary["checks"]["auth"] = {"registered": True, "login": True}

            profile = client.put(
                f"{base_url}/profile/student",
                headers=headers,
                json={
                    "target_role": "Backend Developer",
                    "skills": [
                        {"name": "Python", "level": "intermediate"},
                        {"name": "SQL", "level": "intermediate"},
                        {"name": "Git", "level": "intermediate"},
                    ],
                },
            )
            profile.raise_for_status()
            summary["checks"]["profile_update"] = profile.status_code

            gap = client.get(
                f"{base_url}/career/gap-analysis",
                params={"occupation": "backend-developer"},
                headers=headers,
            )
            gap.raise_for_status()
            gap_body = gap.json()
            summary["checks"]["gap_analysis"] = {
                "occupation": gap_body["occupation_name"],
                "readiness_score": gap_body["readiness_score"],
                "matched_count": gap_body["matched_count"],
                "required_count": gap_body["required_count"],
            }

            recommendations = client.get(
                f"{base_url}/career/recommendations",
                params={"limit": 3},
                headers=headers,
            )
            recommendations.raise_for_status()
            summary["checks"]["recommendations"] = [
                item["title"] for item in recommendations.json()["recommendations"]
            ]

            catalog = client.get(
                f"{base_url}/career/learning-resources", headers=headers
            )
            catalog.raise_for_status()
            detail = client.get(
                f"{base_url}/career/learning-resources/python", headers=headers
            )
            detail.raise_for_status()
            summary["checks"]["learning_resources"] = {
                "catalog_count": catalog.json()["supported_skill_count"],
                "detail_skill": detail.json()["skill"],
                "resource_count": len(detail.json()["resources"]),
            }

            roadmap = client.post(
                f"{base_url}/roadmap/generate",
                json={"occupation": "Backend Developer"},
                headers=headers,
            )
            roadmap.raise_for_status()
            roadmap_body = roadmap.json()
            summary["checks"]["roadmap"] = {
                "steps": len(roadmap_body["steps"]),
                "all_steps_have_resource": all(
                    step.get("preferred_resource") for step in roadmap_body["steps"]
                ),
            }

            if not skip_live:
                opportunities = client.get(
                    f"{base_url}/career/opportunities",
                    params={"query": "python", "limit": 3},
                    headers=headers,
                )
                opportunities.raise_for_status()
                body = opportunities.json()
                summary["checks"]["live_opportunities"] = {
                    "status": "available" if body["available"] else "unavailable",
                    "source": body["source"],
                    "returned_count": body["returned_count"],
                    "notice": body.get("notice"),
                }

            unauthorized = client.get(
                f"{base_url}/career/learning-resources"
            )
            summary["checks"]["auth_required"] = unauthorized.status_code == 401

        summary["ok"] = True
        return summary
    except Exception as exc:
        summary["ok"] = False
        summary["error"] = f"{type(exc).__name__}: {exc}"
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        log_handle.close()
        try:
            output = log_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            output = ""
        summary["server_output_tail"] = output[-3000:]
        return summary
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        if not log_handle.closed:
            log_handle.close()
        for path in temp_dir.glob("*"):
            try:
                path.unlink()
            except OSError:
                pass
        try:
            temp_dir.rmdir()
        except OSError:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-live",
        action="store_true",
        help="Skip the outbound Jobicy request.",
    )
    args = parser.parse_args()
    summary = run(skip_live=args.skip_live)
    print(json.dumps(summary, indent=2))
    return 0 if summary.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
