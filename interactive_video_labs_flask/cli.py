from __future__ import annotations

import argparse
import importlib
import os
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent


def _ensure_repo_on_path() -> None:
    root_str = str(REPO_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _load_flask_app(target: str) -> Any:
    """Load a Flask app instance or factory from 'module:attr'."""
    module_name, sep, attr_name = target.partition(":")
    if not sep or not module_name or not attr_name:
        raise ValueError(
            f"Invalid Flask app target '{target}'. Expected 'module:attribute' (e.g. 'app:create_app')."
        )

    module = importlib.import_module(module_name)
    obj = getattr(module, attr_name)
    return obj() if callable(obj) and not hasattr(obj, "wsgi_app") else obj


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ivlabs-flask",
        description="Run the interactive-video-labs Flask server.",
    )
    parser.add_argument(
        "--app",
        default=os.getenv("IVLABS_FLASK_APP", "interactive_video_labs_flask:create_app"),
        help="Flask app or factory import path (e.g. 'interactive_video_labs_flask:create_app')",
    )
    parser.add_argument(
        "--host",
        default=os.getenv("HOST", "127.0.0.1"),
        help="Bind host (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", "5000")),
        help="Bind port (default: 5000)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=_env_bool("FLASK_DEBUG", False),
        help="Enable Flask debug mode (default from FLASK_DEBUG or false)",
    )
    parser.add_argument(
        "--no-debug",
        action="store_false",
        dest="debug",
        help="Disable Flask debug mode",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        default=_env_bool("RELOAD", True),
        help="Enable Werkzeug reloader (default from RELOAD or true)",
    )
    parser.add_argument(
        "--no-reload",
        action="store_false",
        dest="reload",
        help="Disable Werkzeug reloader",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    _ensure_repo_on_path()
    args = _build_parser().parse_args(argv)

    app = _load_flask_app(args.app)
    app.run(
        host=args.host,
        port=args.port,
        debug=args.debug,
        use_reloader=args.reload,
    )


if __name__ == "__main__":
    main()