"""Flask adapter for interactive-video-labs-core."""

from .app import create_app
from .stream_routes import StreamTokenPayload, create_blueprint

__all__ = ["create_app", "create_blueprint", "StreamTokenPayload"]
