from interactive_video_backend_core.logic import DecisionLedgerEngine

from .models import (
    TransitionValidationRequest,
    TransitionValidationResponse,
)


def validate_transition(
    request: TransitionValidationRequest,
) -> TransitionValidationResponse:
    try:
        DecisionLedgerEngine.validate_transition(
            request.current_node,
            request.choice_id,
            request.allowed_choices,
        )
    except ValueError:
        return TransitionValidationResponse(valid=False)
    return TransitionValidationResponse(valid=True)
