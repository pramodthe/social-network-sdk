from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient

from examples.reference.api.app import create_app

ROOT = Path(__file__).resolve().parents[1]


def payload(name: str) -> dict:
    with (ROOT / "examples" / "payloads" / "valid" / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def create_agent_payload() -> dict:
    persona = payload("agent_persona.json")
    return {
        "userId": persona["userId"],
        "status": persona["status"],
        "profile": persona["profile"],
        "preferences": persona["preferences"],
        "constraints": persona["constraints"],
        "discovery": persona["discovery"],
        "disclosure": persona.get("disclosure", {}),
    }


def test_reference_api_smoke_flow() -> None:
    client = TestClient(create_app())
    first = client.post("/agents", json=create_agent_payload())
    second = client.post("/agents", json=create_agent_payload())
    assert first.status_code == 200
    assert second.status_code == 200
    first_agent = first.json()
    second_agent = second.json()

    discovery_request = payload("discovery_request.json")
    discovery_request["requestingAgentId"] = first_agent["id"]
    discovery = client.post("/discovery", json=discovery_request)
    assert discovery.status_code == 200
    assert discovery.json()["results"]

    created = client.post(
        "/conversations",
        json={
            "initiatorAgentId": first_agent["id"],
            "responderAgentId": second_agent["id"],
            "intent": "being_hired",
            "firstMessage": "Priya is open to senior backend roles in fintech.",
        },
    )
    assert created.status_code == 200
    conversation = created.json()["conversation"]
    assert conversation["state"] == "active"

    turn = client.post(
        f"/conversations/{conversation['id']}/turns",
        json={
            "actorAgentId": first_agent["id"],
            "outputAttempts": [
                {
                    "content": "Priya builds distributed systems.",
                    "decision": "continue",
                    "factsExtracted": {},
                    "confidence": 0.9,
                    "processingMs": 5,
                    "reason": "",
                }
            ],
        },
    )
    assert turn.status_code == 200
    assert turn.json()["message"]["turn"] == 1
