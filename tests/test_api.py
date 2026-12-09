import json

from interactive_video_labs_flask import create_app


def make_app(tmp_path):
    database_url = f"sqlite+aiosqlite:///{tmp_path / 'interactive_video.db'}"
    return create_app(database_url)


def test_health_and_transition_validation(tmp_path):
    client = make_app(tmp_path).test_client()

    health = client.get("/health")
    valid = client.post(
        "/transitions/validate",
        json={
            "current_node": "question-1",
            "choice_id": "answer-b",
            "allowed_choices": ["answer-a", "answer-b"],
        },
    )
    invalid = client.post(
        "/transitions/validate",
        json={
            "current_node": "question-1",
            "choice_id": "answer-c",
            "allowed_choices": ["answer-a", "answer-b"],
        },
    )

    assert health.status_code == 200
    assert health.json == {"status": "ok"}
    assert valid.status_code == 200
    assert valid.json == {"valid": True}
    assert invalid.status_code == 200
    assert invalid.json == {"valid": False}


def test_save_and_resume_decision(tmp_path):
    client = make_app(tmp_path).test_client()
    decision = {
        "user_id": "user-123",
        "session_id": "session-456",
        "video_id": "video-789",
        "node_id": "question-1",
        "choice_id": "answer-b",
        "timestamp": 12.5,
        "metadata": {"source": "web"},
    }

    saved = client.post("/decisions", json=decision)
    resumed = client.get("/sessions/user-123/session-456")
    missing = client.get("/sessions/user-123/missing-session")

    assert saved.status_code == 201
    assert saved.json == {"status": "saved"}
    assert resumed.status_code == 200
    assert resumed.json["last_node_id"] == "question-1"
    assert resumed.json["last_timestamp"] == 12.5
    assert missing.status_code == 200
    assert missing.json is None


def test_invalid_request_body_returns_422(tmp_path):
    response = make_app(tmp_path).test_client().post(
        "/transitions/validate",
        data=json.dumps({"current_node": "question-1"}),
        content_type="application/json",
    )

    assert response.status_code == 422
    assert "detail" in response.json
