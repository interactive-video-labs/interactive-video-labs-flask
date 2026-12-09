# Contributing

Thank you for your interest in contributing to `interactive-video-labs-flask`.

We welcome focused improvements to the Flask adapter, HTTP handling, tests,
documentation, and developer tooling. Contributions should remain compatible
with Python 3.10 and newer.

Please open an issue before starting a large feature or public API change.
Please also follow the project's [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to Contribute

- Report bugs or unexpected API behavior.
- Improve Flask routes, application setup, or framework integration.
- Add or improve tests and documentation.
- Fix typing, packaging, or dependency issues.

Core decision logic, models, and storage contracts belong in
[`interactive-video-labs-core`](https://github.com/interactive-video-labs/interactive-video-labs-core).
Keep this repository focused on adapting the core package to Flask.

## Development Setup

### Prerequisites

- Python 3.10 or newer
- Poetry
- Git

### Clone and Install

```bash
git clone https://github.com/interactive-video-labs/interactive-video-labs-flask.git
cd interactive-video-labs-flask
poetry install
```

The adapter depends on `interactive-video-labs-core` 0.3.2 or newer. When
developing against an unpublished core version, install that version into the
Poetry environment before working on this adapter.

Prefix project commands with `poetry run`, or use the Poetry environment
directly.

## Project Structure

```text
interactive-video-labs-flask/
├── interactive_video_labs_flask/
│   ├── app.py
│   ├── models.py
│   ├── routes.py
│   └── stream_routes.py
├── tests/
│   ├── test_api.py
│   └── test_stream_tokens.py
├── .github/
│   ├── dependabot.yml
│   └── workflows/
│       └── test.yml
├── pyproject.toml
├── README.md
├── DEVELOPER.md
├── CODE_OF_CONDUCT.md
└── SECURITY.md
```

### Core Modules

- `app.py` creates the Flask app and configures the async SQLAlchemy repository.
- `models.py` contains adapter-specific request and response models.
- `routes.py` adapts core transition validation for Flask endpoints.
- `stream_routes.py` creates a mountable blueprint for stream-token endpoints.

Keep Flask-specific request handling in this package. Reuse
`interactive-video-labs-core` for shared decision logic, models, and storage
contracts.

## Making Changes

1. Create a focused branch from the latest default branch.
2. Make the smallest complete change that solves the problem.
3. Follow existing naming, typing, and code organization conventions.
4. Add or update tests for behavior changes.
5. Run the relevant tests and package checks.
6. Update documentation when public behavior or setup changes.

Use descriptive branch names, such as:

```text
fix/session-resume-response
feature/transition-endpoint
docs/improve-setup-guide
test/api-error-cases
```

## Running Tests and Build Checks

Run the test suite:

```bash
poetry run pytest
```

The tests exercise the Flask test client, async endpoints, SQLite persistence,
request validation, and stream-token blueprint. Use a temporary file-backed
SQLite database in tests rather than an in-memory database, because Flask runs
async views on per-request event loops.

Build the package distributions with:

```bash
poetry build
```

## Code and API Guidelines

- Keep changes focused on the Flask adapter.
- Preserve the public API and response behavior unless a change is intentional
  and documented.
- Add type hints to public interfaces and follow existing project patterns.
- Reuse the existing Pydantic and SQLAlchemy dependencies.
- Keep authorization and entitlement loading in the host application's
  entitlement checker; never trust client-supplied identity for stream tokens.
- Use the consuming application's migration tooling for production schema
  changes; automatic table creation is intended for simple setups.
- Add tests for route behavior, validation, and adapter integration.

## Pull Requests

Pull requests should include:

- A clear summary of the change and why it is needed.
- Tests for new or modified behavior.
- Documentation updates when applicable.
- Compatibility or migration notes for changes affecting consumers.
- Links to related issues.

Before submitting, run:

```bash
poetry run pytest
poetry build
git diff --check
```

Keep pull requests focused and separate unrelated changes.

The `test.yml` GitHub Actions workflow runs the test suite on pushes and pull
requests targeting `main` across Python 3.10 through 3.13. Dependabot checks
Python dependencies and GitHub Actions weekly.

## Bug Reports

Please include:

- A clear description of the issue.
- Steps to reproduce it.
- Expected and actual behavior.
- Python and dependency versions.
- Relevant logs or stack traces.
- A minimal code example when possible.

Do not include credentials, private keys, personal data, or production database
contents in bug reports or test data.

## License

By contributing, you agree that your contributions will be licensed under the
[MIT License](LICENSE).
