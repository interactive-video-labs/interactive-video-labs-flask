# Developer Guide

This guide covers local setup, running the Flask adapter, and testing changes.

## Requirements

- Python 3.10 or newer
- Poetry
- Git

## Setup

Clone the repository and install its dependencies:

```bash
git clone https://github.com/interactive-video-labs/interactive-video-labs-flask.git
cd interactive-video-labs-flask
poetry install
```

The adapter depends on `interactive-video-labs-core` 0.3.2 or newer. If you are
developing against an unpublished core version, install it into the Poetry
environment from its repository before working on this wrapper.

## Run the App

Start Flask's development server using the application factory:

```bash
poetry run flask --app 'interactive_video_labs_flask:create_app' run --debug
```

The default app uses `sqlite+aiosqlite:///./interactive_video.db` and creates
the core ORM tables on the first request. Supply another async SQLAlchemy URL
when constructing the app:

```python
from interactive_video_labs_flask import create_app

app = create_app("postgresql+asyncpg://user:password@localhost/interactive_video")
```

Use a persistent database URL. Flask runs each async view on a per-request
event loop, so in-memory SQLite databases are not suitable for this adapter's
async persistence.

## Run Tests

Run the test suite:

```bash
poetry run pytest
```

Tests use Flask's test client and temporary file-backed SQLite databases.

## Build the Package

Build source and wheel distributions with:

```bash
poetry build
```

## GitHub Actions and Dependency Updates

The `.github/workflows/test.yml` workflow runs the test suite on pushes and
pull requests targeting `main`, using Python 3.10 through 3.13.
`.github/dependabot.yml` checks Python dependencies and GitHub Actions weekly.
The `.github/workflows/publish.yml` workflow tests and builds the package before
publishing to PyPI when a GitHub release is published. Configure PyPI trusted
publishing for this repository with the `pypi` environment. Manual dispatch
publishes the current project version.

## Package Layout

```text
interactive_video_labs_flask/
├── __init__.py         # Public package exports
├── app.py              # App factory and decision/session endpoints
├── models.py           # Adapter request and response models
├── routes.py           # Transition validation adapter
└── stream_routes.py    # Mountable stream-token blueprint
tests/
├── test_api.py
└── test_stream_tokens.py
```

## Implementation Notes

- Keep shared decision logic, core data models, and persistence contracts in
  `interactive-video-labs-core`.
- Use `SQLAlchemySessionRepository` for decision persistence.
- Register `create_blueprint` with the host application's authentication and
  entitlement checker, and its stream-signing implementation.
- The stream-token checker must retrieve current entitlement data from trusted
  server-side state for both issuance and refresh.
- Stream-token validation failures return HTTP `422`; entitlement
  authorization failures return HTTP `403`. Host authentication checkers may
  raise Werkzeug HTTP exceptions such as `Unauthorized`.
- The app factory creates ORM tables on first request for simple deployments.
  Use the consuming application's migration tooling for production schema
  changes.
- Keep signer and audit-hook failures visible; do not silently convert them to
  successful responses.
