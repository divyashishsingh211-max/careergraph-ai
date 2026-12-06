"""Minimal, read-only MCP server over stdio (stdlib only).

Why this exists
---------------
The repository does not depend on the official MCP SDK. This module implements
the small, stable JSON-RPC subset that MCP clients use for tool discovery and
tool calls:

* ``initialize`` / ``notifications/initialized``
* ``ping``
* ``tools/list``
* ``tools/call``

Transport is newline-delimited JSON-RPC 2.0 on stdin/stdout (the MCP stdio
transport). No HTTP listener, authentication layer, database access or write
operation is exposed. Tools read only the checked-in curated datasets.

Run from ``backend/``::

    python -m app.mcp_server

Example client configuration::

    {"command": "python", "args": ["-m", "app.mcp_server"],
     "cwd": "/path/to/repo/backend"}

Security boundary
-----------------
This server is a local developer/integration surface. It has no access to user
accounts, profiles, resumes, mentorship records, tokens or the configured SQL
database. It does not mutate files or the skill graph. Do not expose a stdio
process as a network service without adding authentication and authorization.

The protocol subset here is intentionally small; it is not a full MCP SDK and
does not claim conformance with every optional capability.
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from app.data import esco as esco_data
from app.data import onet as onet_data
from app.data.learning_resources import (
    direct_prerequisites,
    get_learning_profile,
    get_learning_skill_by_slug,
    supported_skills,
)
from app.data.occupations import get_occupation, list_occupations
from app.data.skills_taxonomy import get_skill_category
from app.services.graph_service import InMemorySkillGraph
from app.services.occupation_recommender import recommend_from_text
from app.services.roadmap_service import dependency_info

SERVER_NAME = "careergraph-ai-readonly"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"
#: Only the protocol revision exercised by the subprocess tests is advertised.
#: A client requesting a newer revision receives this supported revision and
#: can decide whether to continue, rather than the server echoing a version it
#: has not verified.
SUPPORTED_PROTOCOL_VERSIONS = frozenset({DEFAULT_PROTOCOL_VERSION})
MAX_RECOMMEND_LIMIT = 20

TOOLS: List[Dict[str, Any]] = [
    {
        "name": "list_occupations",
        "description": (
            "List the curated CareerGraph occupation catalog with required-skill "
            "counts. Read-only."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_occupation",
        "description": (
            "Get one curated occupation with its required and optional skills. "
            "Read-only."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Occupation key, name or alias, e.g. 'backend-developer'.",
                }
            },
            "required": ["key"],
            "additionalProperties": False,
        },
    },
    {
        "name": "dataset_metadata",
        "description": (
            "Return version, licence and attribution metadata for the checked-in "
            "ESCO and O*NET subsets. Read-only."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_learning_resources",
        "description": (
            "List skills with curated study resources, or get resources, practice "
            "projects and prerequisites for one skill. Read-only; no certificates."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "skill": {
                    "type": "string",
                    "description": "Canonical skill name or slug, e.g. 'Python' or 'shell-bash'. Omit to list the catalog.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "skill_dependencies",
        "description": (
            "Get curated prerequisite and dependent skills for a canonical skill. "
            "Read-only, in-memory graph only."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "skill": {"type": "string", "description": "Canonical skill name, e.g. 'React'."}
            },
            "required": ["skill"],
            "additionalProperties": False,
        },
    },
    {
        "name": "recommend_occupations",
        "description": (
            "Rank O*NET IT occupations by TF-IDF lexical similarity to supplied "
            "skill names. Not a probability or qualification judgement. Read-only."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "skills": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 30,
                    "description": "Skill names to use as the query.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_RECOMMEND_LIMIT,
                },
            },
            "required": ["skills"],
            "additionalProperties": False,
        },
    },
]


class ToolError(Exception):
    """A safe tool failure; the message is returned to the client as text."""


def _require_string(arguments: Dict[str, Any], name: str) -> str:
    value = arguments.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ToolError(f"'{name}' must be a non-empty string.")
    return value.strip()


def _list_occupations(_arguments: Dict[str, Any]) -> Any:
    return list_occupations()


def _get_occupation(arguments: Dict[str, Any]) -> Any:
    key = _require_string(arguments, "key")
    occupation = get_occupation(key)
    if occupation is None:
        raise ToolError(f"Unknown occupation: {key!r}.")
    return occupation


def _dataset_metadata(_arguments: Dict[str, Any]) -> Any:
    return {"esco": esco_data.metadata(), "onet": onet_data.metadata()}


def _get_learning_resources(arguments: Dict[str, Any]) -> Any:
    skill = arguments.get("skill")
    if skill is None or (isinstance(skill, str) and not skill.strip()):
        return {
            "skills": [
                {
                    "skill": name,
                    "category": get_skill_category(name),
                }
                for name in supported_skills()
            ]
        }
    if not isinstance(skill, str):
        raise ToolError("'skill' must be a string when supplied.")
    skill = skill.strip()
    canonical = (
        skill if get_learning_profile(skill) else get_learning_skill_by_slug(skill)
    )
    profile = get_learning_profile(canonical) if canonical else None
    if profile is None or canonical is None:
        raise ToolError(f"No curated learning resources for skill: {skill!r}.")
    return {
        "skill": canonical,
        "category": get_skill_category(canonical),
        "description": profile.get("description", ""),
        "why_it_matters": profile.get("why_it_matters", ""),
        "resources": profile.get("resources", []),
        "practice_projects": profile.get("projects", []),
        "prerequisites": direct_prerequisites(canonical),
        "certificate_note": (
            "Curated study links only. Completing a resource does not by itself "
            "prove competence or grant a CareerGraph certificate."
        ),
    }


def _skill_dependencies(arguments: Dict[str, Any]) -> Any:
    skill = _require_string(arguments, "skill")
    graph = InMemorySkillGraph()
    info = dependency_info(graph, skill)
    return info.model_dump()


def _recommend_occupations(arguments: Dict[str, Any]) -> Any:
    skills = arguments.get("skills")
    if not isinstance(skills, list) or not skills:
        raise ToolError("'skills' must be a non-empty array of strings.")
    clean = [item.strip() for item in skills if isinstance(item, str) and item.strip()]
    if not clean:
        raise ToolError("'skills' must contain at least one non-empty string.")
    limit = arguments.get("limit", 5)
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ToolError("'limit' must be an integer.")
    limit = max(1, min(limit, MAX_RECOMMEND_LIMIT))
    results = recommend_from_text(" ".join(clean), limit=limit, skill_names=clean)
    return {
        "query_skill_count": len(clean),
        "recommendations": results,
        "methodology": (
            "TF-IDF cosine lexical similarity over O*NET 31.0 text. Not a trained "
            "model, hiring probability or qualification judgement."
        ),
    }


TOOL_HANDLERS = {
    "list_occupations": _list_occupations,
    "get_occupation": _get_occupation,
    "dataset_metadata": _dataset_metadata,
    "get_learning_resources": _get_learning_resources,
    "skill_dependencies": _skill_dependencies,
    "recommend_occupations": _recommend_occupations,
}


def _error(message_id: Any, code: int, message: str) -> Dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": code, "message": message},
    }


def _result(message_id: Any, result: Dict[str, Any]) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message_id, "result": result}


def _tool_result(payload: Any, *, is_error: bool = False) -> Dict[str, Any]:
    text = json.dumps(payload, ensure_ascii=True, indent=2)
    return {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }


def handle_message(message: Any) -> Optional[Dict[str, Any]]:
    """Handles one decoded JSON-RPC message; returns a response or ``None``."""
    if not isinstance(message, dict):
        return _error(None, -32600, "Invalid Request")

    method = message.get("method")
    message_id = message.get("id")
    is_notification = "id" not in message

    if method == "initialize":
        params = message.get("params") or {}
        requested = params.get("protocolVersion") if isinstance(params, dict) else None
        protocol = (
            requested
            if isinstance(requested, str) and requested in SUPPORTED_PROTOCOL_VERSIONS
            else DEFAULT_PROTOCOL_VERSION
        )
        return _result(
            message_id,
            {
                "protocolVersion": protocol,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "Read-only tools over curated CareerGraph datasets. No user "
                    "accounts, resumes or write operations are exposed."
                ),
            },
        )

    if method in {"notifications/initialized", "notifications/cancelled"}:
        return None

    if method == "ping":
        return _result(message_id, {})

    if method == "tools/list":
        return _result(message_id, {"tools": TOOLS})

    if method == "tools/call":
        params = message.get("params") or {}
        if not isinstance(params, dict):
            return _error(message_id, -32602, "Invalid params")
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or name not in TOOL_HANDLERS:
            return _error(message_id, -32602, f"Unknown tool: {name!r}")
        if not isinstance(arguments, dict):
            return _error(message_id, -32602, "Tool arguments must be an object")
        try:
            payload = TOOL_HANDLERS[name](arguments)
        except ToolError as exc:
            return _result(message_id, _tool_result({"error": str(exc)}, is_error=True))
        except Exception:  # pragma: no cover - defensive boundary
            return _result(
                message_id,
                _tool_result({"error": "Tool execution failed."}, is_error=True),
            )
        return _result(message_id, _tool_result(payload))

    if is_notification:
        return None
    return _error(message_id, -32601, f"Method not found: {method!r}")


def serve(stdin=sys.stdin, stdout=sys.stdout) -> int:
    """Serves newline-delimited JSON-RPC until stdin closes."""
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response: Optional[Dict[str, Any]] = _error(None, -32700, "Parse error")
        else:
            response = handle_message(message)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=True) + "\n")
            stdout.flush()
    return 0


def main() -> int:
    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
