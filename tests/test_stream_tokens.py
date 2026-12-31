from datetime import datetime

from interactive_video_labs_flask import create_blueprint
from interactive_video_backend_core.logic import (
    AbstractStreamSigner,
    AbstractStreamTokenAuditHook,
)
from interactive_video_backend_core.models import (
    CdnCandidate,
    PlaybackEntitlement,
    StreamCredential,
    StreamTokenAuditEvent,
    StreamTokenRequest,
)
from flask import Flask


class FakeSigner(AbstractStreamSigner):
    def __init__(self):
        self.calls: list[datetime] = []

    async def sign(
        self,
        request: StreamTokenRequest,
        expires_at: datetime,
    ) -> StreamCredential:
        self.calls.append(expires_at)
        return StreamCredential(signed_url=f"https://cdn.example/{request.video_id}")


class RecordingAuditHook(AbstractStreamTokenAuditHook):
    def __init__(self):
        self.events: list[StreamTokenAuditEvent] = []

    async def record_event(self, event: StreamTokenAuditEvent) -> None:
        self.events.append(event)


def test_issue_and_refresh_tokens():
    signer = FakeSigner()
    audit_hook = RecordingAuditHook()

    async def entitlement_checker(request, payload):
        assert request.path.startswith("/api/ivl/")
        return PlaybackEntitlement(
            user_id="user-1",
            session_id=payload.session_id,
            allowed_video_ids={payload.video_id},
        )

    app = Flask(__name__)
    app.register_blueprint(
        create_blueprint(
            stream_signer=signer,
            entitlement_checker=entitlement_checker,
            audit_hook=audit_hook,
        ),
        url_prefix="/api/ivl",
    )
    client = app.test_client()

    issued = client.post(
        "/api/ivl/stream-token",
        json={"session_id": "session-1", "video_id": "video-1"},
    )
    refreshed = client.post(
        "/api/ivl/stream-token/refresh",
        json={"session_id": "session-1", "video_id": "video-1"},
    )

    assert issued.status_code == 200
    assert issued.json["signed_url"] == "https://cdn.example/video-1"
    assert issued.json["session_id"] == "session-1"
    assert refreshed.status_code == 200
    assert len(signer.calls) == 2
    assert [event.action for event in audit_hook.events] == ["issued", "refreshed"]


def test_unauthorized_entitlement_and_invalid_payloads_are_rejected():
    signer = FakeSigner()

    async def unauthorized_checker(request, payload):
        from werkzeug.exceptions import Unauthorized

        raise Unauthorized(description="Authentication required.")

    app = Flask(__name__)
    app.register_blueprint(
        create_blueprint(
            stream_signer=signer,
            entitlement_checker=unauthorized_checker,
        ),
        url_prefix="/api/ivl",
    )
    client = app.test_client()

    unauthorized = client.post(
        "/api/ivl/stream-token",
        json={"session_id": "session-1", "video_id": "video-1"},
    )
    invalid = client.post(
        "/api/ivl/stream-token",
        json={
            "session_id": "session-1",
            "video_id": "video-1",
            "ttl_seconds": 10,
        },
    )

    assert unauthorized.status_code == 401
    assert invalid.status_code == 422
    assert signer.calls == []


def test_refresh_forwards_failover_context_and_returns_aliases():
    captured_requests: list[StreamTokenRequest] = []
    audit_hook = RecordingAuditHook()

    class MultiCdnSigner(AbstractStreamSigner):
        async def sign(
            self,
            request: StreamTokenRequest,
            expires_at: datetime,
        ) -> StreamCredential:
            captured_requests.append(request)
            return StreamCredential(
                signed_url=f"https://primary.example/{request.video_id}?sig=main",
                expires_at=expires_at,
                fallback_urls=[
                    CdnCandidate(
                        id="backup-1",
                        url=f"https://backup.example/{request.video_id}?sig=bak",
                        expires_at=expires_at,
                    )
                ],
            )

    async def entitlement_checker(request, payload):
        return PlaybackEntitlement(
            user_id="user-1",
            session_id=payload.session_id,
            allowed_video_ids={payload.video_id},
        )

    app = Flask(__name__)
    app.register_blueprint(
        create_blueprint(
            stream_signer=MultiCdnSigner(),
            entitlement_checker=entitlement_checker,
            audit_hook=audit_hook,
        ),
        url_prefix="/api/ivl",
    )
    client = app.test_client()

    refreshed = client.post(
        "/api/ivl/stream-token/refresh",
        json={
            "session_id": "session-1",
            "video_id": "video-1",
            "reason": "cdn_failover",
            "failedUrl": "https://cdn-old.example/video-1?sig=secret",
            "statusCode": 503,
            "currentTime": 42.5,
        },
    )

    assert refreshed.status_code == 200
    body = refreshed.json
    assert isinstance(body["expiresAt"], int)
    assert body["fallbackUrls"] == [
        {
            "id": "backup-1",
            "url": "https://backup.example/video-1?sig=bak",
            "expiresAt": body["expiresAt"],
        }
    ]

    assert captured_requests[0].reason == "cdn_failover"
    assert captured_requests[0].failed_url == "https://cdn-old.example/video-1?sig=secret"
    assert captured_requests[0].status_code == 503
    assert captured_requests[0].current_time == 42.5

    event = audit_hook.events[0]
    assert event.action == "refreshed"
    assert event.reason == "cdn_failover"
    assert event.status_code == 503
    assert event.current_time == 42.5
    assert "secret" not in str(event.model_dump(mode="json"))
