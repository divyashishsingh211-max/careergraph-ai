"""End-to-end tests for the read-only stdio MCP server.

The server is started exactly as a client would start it and driven with
newline-delimited JSON-RPC messages. Tests assert both the protocol envelope
and that tools return curated data rather than invented values.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _run(messages: list[dict]) -> list[dict]:
    payload = "\n".join(json.dumps(message) for message in messages) + "\n"
    completed = subprocess.run(
        [sys.executable, "-m", "app.mcp_server"],
        input=payload,
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    return [
        json.loads(line)
        for line in completed.stdout.splitlines()
        if line.strip()
    ]


def _tool_payload(response: dict) -> dict:
    assert response["result"]["isError"] is False, response
    content = response["result"]["content"]
    assert content[0]["type"] == "text"
    return json.loads(content[0]["text"])


def test_initialize_tools_list_and_notification_handling():
    responses = _run(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1.0"},
                },
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "initialize",
                "params": {"protocolVersion": "2099-01-01"},
            },
        ]
    )

    # The notification must not produce a response.
    assert [response["id"] for response in responses] == [1, 2, 3, 4]
    initialized = responses[0]["result"]
    assert initialized["protocolVersion"] == "2024-11-05"
    assert initialized["serverInfo"]["name"] == "careergraph-ai-readonly"
    assert "tools" in initialized["capabilities"]
    assert initialized["instructions"].lower().startswith("read-only")

    tools = {tool["name"]: tool for tool in responses[1]["result"]["tools"]}
    assert set(tools) == {
        "list_occupations",
        "get_occupation",
        "dataset_metadata",
        "get_learning_resources",
        "skill_dependencies",
        "recommend_occupations",
    }
    assert tools["get_occupation"]["inputSchema"]["required"] == ["key"]
    assert responses[2]["result"] == {}
    # An unsupported future revision falls back to the tested revision instead
    # of being echoed as if it were supported.
    assert responses[3]["result"]["protocolVersion"] == "2024-11-05"


def test_occupation_and_metadata_tools_return_curated_data():
    responses = _run(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "list_occupations", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "get_occupation",
                    "arguments": {"key": "backend-developer"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "dataset_metadata", "arguments": {}},
            },
        ]
    )

    occupations = _tool_payload(responses[0])
    assert len(occupations) == 7
    assert {item["key"] for item in occupations} >= {
        "backend-developer",
        "frontend-developer",
    }

    backend = _tool_payload(responses[1])
    assert backend["key"] == "backend-developer"
    assert "Python" in {skill["name"] for skill in backend["required_skills"]}

    metadata = _tool_payload(responses[2])
    assert metadata["esco"]["dataset"] == "ESCO"
    assert metadata["onet"]["dataset"] == "O*NET"
    assert "CC BY" in metadata["onet"]["license"]


def test_learning_and_dependency_tools_use_curated_resources():
    responses = _run(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "get_learning_resources", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "get_learning_resources",
                    "arguments": {"skill": "react"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "skill_dependencies",
                    "arguments": {"skill": "React"},
                },
            },
        ]
    )

    catalog = _tool_payload(responses[0])
    assert len(catalog["skills"]) >= 40

    react = _tool_payload(responses[1])
    assert react["skill"] == "React"
    assert react["resources"]
    assert react["practice_projects"]
    assert "JavaScript" in react["prerequisites"]
    assert "does not" in react["certificate_note"]

    dependencies = _tool_payload(responses[2])
    assert dependencies["skill"] == "React"
    assert dependencies["known"] is True
    assert any(
        item["skill"] == "JavaScript" for item in dependencies["prerequisites"]
    )


def test_recommendation_tool_is_bounded_and_labelled():
    responses = _run(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "recommend_occupations",
                    "arguments": {
                        "skills": ["Python", "SQL", "Docker", "Linux"],
                        "limit": 3,
                    },
                },
            }
        ]
    )
    payload = _tool_payload(responses[0])
    assert payload["query_skill_count"] == 4
    assert 1 <= len(payload["recommendations"]) <= 3
    assert "not a trained model" in payload["methodology"].lower()
    for item in payload["recommendations"]:
        assert item["onet_url"].startswith("https://www.onetonline.org/")
        assert 0.0 <= item["similarity"] <= 1.0


def test_unknown_tool_and_invalid_arguments_are_reported_not_crashed():
    responses = _run(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "delete_everything", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "get_occupation",
                    "arguments": {"key": "astronaut"},
                },
            },
            {"jsonrpc": "2.0", "id": 3, "method": "does/not/exist"},
        ]
    )

    assert responses[0]["error"]["code"] == -32602
    assert responses[1]["result"]["isError"] is True
    assert "Unknown occupation" in responses[1]["result"]["content"][0]["text"]
    assert responses[2]["error"]["code"] == -32601
