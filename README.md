# interactive-video-labs-flask

<p align="center">
  <img src="https://interactive-video-labs.github.io/img/logo.svg" width="200" alt="Interactive Video Labs Logo" />
</p>

<p align="center">
  <a href="https://pypi.org/project/interactive-video-labs-flask/">
    <img src="https://img.shields.io/pypi/v/interactive-video-labs-flask" alt="PyPI Version" />
  </a>
  <a href="https://pypi.org/project/interactive-video-labs-flask/">
    <img src="https://img.shields.io/pypi/l/interactive-video-labs-flask" alt="PyPI License" />
  </a>
  <a href="https://pypi.org/project/interactive-video-labs-flask/">
    <img src="https://img.shields.io/pypi/dm/interactive-video-labs-flask" alt="PyPI Downloads" />
  </a>
  <a href="https://github.com/interactive-video-labs/interactive-video-labs-flask/actions/workflows/test.yml">
    <img src="https://github.com/interactive-video-labs/interactive-video-labs-flask/actions/workflows/test.yml/badge.svg" alt="Build Status" />
  </a>
  <a href="CODE_OF_CONDUCT.md">
    <img src="https://img.shields.io/badge/code_of_conduct-enforced-blue.svg" alt="Code of Conduct Enforced" />
  </a>
  <a href="SECURITY.md">
    <img src="https://img.shields.io/badge/security-policy-blue.svg" alt="Security Policy" />
  </a>
  <a href="https://github.com/interactive-video-labs/interactive-video-labs-flask/stargazers">
    <img src="https://img.shields.io/github/stars/interactive-video-labs/interactive-video-labs-flask?style=social" alt="GitHub Stars" />
  </a>
  <a href="https://github.com/interactive-video-labs/interactive-video-labs-flask/issues">
    <img src="https://img.shields.io/github/issues/interactive-video-labs/interactive-video-labs-flask" alt="Open Issues" />
  </a>
  <a href="https://github.com/interactive-video-labs/interactive-video-labs-flask/commits">
    <img src="https://img.shields.io/github/last-commit/interactive-video-labs/interactive-video-labs-flask" alt="Last Commit" />
  </a>
</p>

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
poetry run ivlabs-server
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
audit_hook=...)`. The audit contract excludes generated credentials, fallback
URLs, and `failed_url`.

`StreamTokenPayload` also accepts optional refresh/failover fields (`reason`,
`failedUrl`/`failed_url`, `statusCode`/`status_code`, and
`currentTime`/`current_time`), forwards them to `AbstractStreamSigner`, and
serializes responses with `by_alias=True` so `expiresAt` (epoch ms) and
`fallbackUrls` (`{ id, url, expiresAt? }`) match `@interactive-video-labs/core`.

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
