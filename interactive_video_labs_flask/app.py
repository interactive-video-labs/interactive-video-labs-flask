import asyncio
import threading
from importlib.metadata import version

from flask import Flask, jsonify, request
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from interactive_video_backend_core.models import (
    DecisionSubmission,
)
from interactive_video_backend_core.orm_models import Base
from interactive_video_backend_core.storage_sqlalchemy import (
    SQLAlchemySessionRepository,
)

from .models import TransitionValidationRequest
from .routes import validate_transition


def create_app(
    database_url: str = "sqlite+aiosqlite:///./interactive_video.db",
) -> Flask:
    app = Flask(__name__)
    app.config["IVL_VERSION"] = version("interactive-video-labs-flask")

    engine = create_async_engine(database_url, poolclass=NullPool)
    session_factory = async_sessionmaker(engine, class_=AsyncSession)
    app.extensions["interactive_video_session_factory"] = session_factory

    schema_initialized = False
    schema_lock = threading.Lock()

    @app.before_request
    async def initialize_database() -> None:
        nonlocal schema_initialized
        if schema_initialized:
            return
        with schema_lock:
            if not schema_initialized:
                async with engine.begin() as connection:
                    await connection.run_sync(Base.metadata.create_all)
                schema_initialized = True

    @app.teardown_appcontext
    async def dispose_engine(error: BaseException | None = None) -> None:
        await engine.dispose()

    @app.errorhandler(ValidationError)
    def handle_validation_error(error: ValidationError):
        return jsonify({"detail": error.errors(include_url=False, include_context=False)}), 422

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/decisions")
    async def save_decision():
        decision = DecisionSubmission.model_validate_json(request.get_data())
        async with session_factory() as session:
            await SQLAlchemySessionRepository(session).save_decision(decision)
        return jsonify({"status": "saved"}), 201

    @app.get("/sessions/<user_id>/<session_id>")
    async def resume_session(user_id: str, session_id: str):
        async with session_factory() as session:
            result = await SQLAlchemySessionRepository(session).get_session_state(
                user_id,
                session_id,
            )
        if result is None:
            return jsonify(None)
        return jsonify(result.model_dump(mode="json"))

    @app.post("/transitions/validate")
    def check_transition():
        payload = TransitionValidationRequest.model_validate_json(request.get_data())
        result = validate_transition(payload)
        return jsonify(result.model_dump())

    return app
