#!/usr/bin/env -S uv run --script

# /// script
# dependencies = ["nox"]
# ///

"""Nox configuration.

Copyright 2022-2026.
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import nox

nox.needs_version = ">=2026.10.20"
nox.options.default_venv_backend = "uv|virtualenv"

STREAM_TYPES = ["REST", "GraphQL"]
AUTH_METHODS = [
    "Bearer Token",
    "JWT",
    "API Key",
    "Basic Auth",
    "OAuth2",
    "Custom or N/A",
]
VISIBILITIES = ["private", "public"]
# Oldest Python the generated projects support. The nox venv may be older (the
# runner's system Python), so uv must not pick it up for `uv lock` or `uv-lock`.
GENERATED_PROJECT_PYTHON = "3.13"
DEPENDENCY_MANAGEMENT_TOOLS = ["Renovate", "Dependabot"]
RUFF_OVERRIDES = """\
extend = "./pyproject.toml"

[lint]
extend-ignore = ["TD003"]
"""


@nox.session(allow_parallel=True)
@nox.parametrize("stream_type", STREAM_TYPES)
@nox.parametrize("auth_method", AUTH_METHODS)
@nox.parametrize("visibility", VISIBILITIES)
@nox.parametrize("dependency_management_tool", DEPENDENCY_MANAGEMENT_TOOLS)
def lint(
    session: nox.sessions.Session,
    stream_type: str,
    auth_method: str,
    visibility: str,
    dependency_management_tool: str,
) -> None:
    """Lint generated project."""
    ref = session.posargs[0] if session.posargs else "HEAD"
    session.env["UV_PYTHON"] = GENERATED_PROJECT_PYTHON

    with TemporaryDirectory() as tmpdir:
        session.run(
            "copier",
            "copy",
            ".",
            tmpdir,
            "--UNSAFE",
            f"--vcs-ref={ref}",
            "--force",
            "--defaults",
            "-d",
            f"tap_stream_type={stream_type}",
            "-d",
            f"tap_auth_method={auth_method}",
            "-d",
            f"repository_visibility={visibility}",
            "-d",
            f"dependency_management_tool={dependency_management_tool}",
            external=True,
        )

        ruff_toml_path = Path(tmpdir).joinpath("ruff.toml")
        with ruff_toml_path.open("w") as ruff_toml:
            ruff_toml.write(RUFF_OVERRIDES)

        # Show generated project structure
        session.log(f"Generated project structure for {dependency_management_tool}:")
        session.run("tree", "-L", "2", "-a", tmpdir, external=True)

        with session.cd(tmpdir):
            session.run("git", "init", external=True)
            session.run("git", "add", ".", external=True)
            session.run("uv", "lock")
            session.run("tox", "l", external=True)
            session.run("tox", "-e", "dependencies", external=True)
            session.run("tox", "-e", "typing", external=True)
            session.run("cat", ".pre-commit-config.yaml", external=True)
            session.run("cat", "pyproject.toml", external=True)
            session.run("zizmor", "--collect=all", "--persona=pedantic", ".github", external=True)
            session.run("prek", "run", "--all-files", external=True)


if __name__ == "__main__":
    nox.main()
