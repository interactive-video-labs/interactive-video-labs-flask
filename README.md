# interactive-video-labs-flask

Flask adapter for [`interactive-video-labs-core`](https://pypi.org/project/interactive-video-labs-core/).

This package provides a Flask application factory for saving viewer decisions,
resuming sessions, and validating transitions. It also exposes a blueprint for
issuing entitlement-checked stream credentials. Decision persistence uses the
core package's async SQLAlchemy repository.

## Requirements

- Python 3.10 or newer
- Flask 3.0 or newer (with async support)
- SQLAlchemy 2.x
- `interactive-video-labs-core` 0.3.2 or newer

## Installation

```bash
pip install interactive-video-labs-flask
```

## Quick start

```python
from interactive_video_labs_flask import create_app

app = create_app("sqlite+aiosqlite:///./interactive_video.db")
```

Run the app with a Flask-compatible WSGI server:

```bash
flask --app 'interactive_video_labs_flask:create_app' run
```

The app creates the core ORM tables on the first request. Use a persistent
database URL; in-memory SQLite databases are not supported because Flask runs
each async view on its own event loop.

## Endpoints

- `GET /health` returns `{"status": "ok"}`.
- `POST /decisions` saves a core `DecisionSubmission` and returns HTTP `201`.
- `GET /sessions/<user_id>/<session_id>` returns the reconstructed session or
  `null` when no decisions exist.
- `POST /transitions/validate` accepts `current_node`, `choice_id`, and
  `allowed_choices`, and returns `{"valid": true|false}`.

Invalid request models return HTTP `422`.

## Stream token blueprint

Register `create_blueprint` with the host application's entitlement checker and
stream signer. The host chooses the prefix; the blueprint adds
`POST /stream-token` and `POST /stream-token/refresh`.

```python
from flask import Flask, Request

from interactive_video_labs_flask import StreamTokenPayload, create_blueprint
from interactive_video_backend_core.logic import AbstractStreamSigner
from interactive_video_backend_core.models import (
    PlaybackEntitlement,
    StreamCredential,
)


class MyCDNSigner(AbstractStreamSigner):
    async def sign(self, token_request, expires_at) -> StreamCredential:
        url = await cdn_client.create_signed_url(
            video_id=token_request.video_id,
            segment_id=token_request.segment_id,
            expires_at=expires_at,
        )
        return StreamCredential(signed_url=url)


async def check_entitlement(
    flask_request: Request,
    payload: StreamTokenPayload,
) -> PlaybackEntitlement:
    user_id = flask_request.headers["X-Authenticated-User"]
    return await load_entitlement(user_id, payload.session_id)


app = Flask(__name__)
app.register_blueprint(
    create_blueprint(
        stream_signer=MyCDNSigner(),
        entitlement_checker=check_entitlement,
    ),
    url_prefix="/api/ivl",
)
```

The checker must authenticate the viewer and retrieve entitlement state from
trusted server-side data on every call, including refresh. It can raise a
Werkzeug `HTTPException` such as `Unauthorized` for missing authentication.
Inactive, expired, mismatched, or non-entitled sessions receive HTTP `403`.
Payload validation errors, including TTL values outside 30–900 seconds, receive
HTTP `422`. Signer and audit-hook failures are not suppressed.

Implement `AbstractStreamTokenAuditHook` to persist successful `issued` and
`refreshed` events, and pass its instance to `create_blueprint(...,
audit_hook=...)`. The audit contract does not include generated credentials.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines and
[DEVELOPER.md](DEVELOPER.md) for local setup, running the app, and tests.

```bash
poetry install
poetry run pytest
```

## Security

Please report suspected vulnerabilities privately according to the
[security policy](SECURITY.md).
