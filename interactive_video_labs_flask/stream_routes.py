import inspect
from collections.abc import Awaitable, Callable

from flask import Blueprint, Request, jsonify, request
from pydantic import BaseModel, Field, ValidationError

from interactive_video_backend_core.logic import (
    AbstractStreamSigner,
    AbstractStreamTokenAuditHook,
    StreamAuthorizationError,
    issue_stream_token,
    refresh_stream_token,
)
from interactive_video_backend_core.models import (
    PlaybackEntitlement,
    StreamTokenRequest,
)


class StreamTokenPayload(BaseModel):
    session_id: str
    video_id: str
    segment_id: str | None = None
    ttl_seconds: int = Field(default=300, ge=30, le=900)


EntitlementChecker = Callable[
    [Request, StreamTokenPayload],
    PlaybackEntitlement | Awaitable[PlaybackEntitlement],
]


def create_blueprint(
    *,
    stream_signer: AbstractStreamSigner,
    entitlement_checker: EntitlementChecker,
    audit_hook: AbstractStreamTokenAuditHook | None = None,
) -> Blueprint:
    """Create stream-token endpoints using host-provided authorization and signing."""
    blueprint = Blueprint("interactive_video_stream_tokens", __name__)

    async def create_token(payload: StreamTokenPayload, *, refresh: bool):
        entitlement_result = entitlement_checker(request, payload)
        if inspect.isawaitable(entitlement_result):
            entitlement = await entitlement_result
        else:
            entitlement = entitlement_result

        if not isinstance(entitlement, PlaybackEntitlement):
            raise TypeError("entitlement_checker must return a PlaybackEntitlement.")

        token_request = StreamTokenRequest(
            user_id=entitlement.user_id,
            session_id=payload.session_id,
            video_id=payload.video_id,
            segment_id=payload.segment_id,
            ttl_seconds=payload.ttl_seconds,
        )
        issue = refresh_stream_token if refresh else issue_stream_token
        try:
            result = await issue(
                token_request,
                entitlement,
                stream_signer,
                audit_hook=audit_hook,
            )
        except StreamAuthorizationError as error:
            from werkzeug.exceptions import Forbidden

            raise Forbidden(description=str(error)) from error
        return jsonify(result.model_dump(mode="json"))

    @blueprint.post("/stream-token")
    async def issue_token():
        try:
            payload = StreamTokenPayload.model_validate_json(request.get_data())
        except ValidationError as error:
            return jsonify(
                {
                    "detail": error.errors(
                        include_url=False,
                        include_context=False,
                    )
                }
            ), 422
        return await create_token(payload, refresh=False)

    @blueprint.post("/stream-token/refresh")
    async def refresh_token():
        try:
            payload = StreamTokenPayload.model_validate_json(request.get_data())
        except ValidationError as error:
            return jsonify(
                {
                    "detail": error.errors(
                        include_url=False,
                        include_context=False,
                    )
                }
            ), 422
        return await create_token(payload, refresh=True)

    return blueprint
