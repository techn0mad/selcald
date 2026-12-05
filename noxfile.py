# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Checks shared by local development and CI.

GitHub Actions runs exactly these sessions (.github/workflows/ci.yml),
so anything CI does can be reproduced on a laptop:

    uv run nox                      # everything CI runs
    uv run nox -l                   # list sessions
    uv run nox -s tests-3.12        # one session
    uv run nox -s lint typecheck    # several

Missing Python versions are downloaded by uv.
"""

import shutil
from pathlib import Path

import nox

nox.options.default_venv_backend = "uv"
# Reuse session venvs locally (`uv sync --locked` still runs each time, so they
# always match uv.lock); a fresh venv spends ~15 s compiling bytecode on first use.
nox.options.reuse_venv = "yes"
nox.options.error_on_missing_interpreters = True

PYTHONS = ["3.11", "3.12", "3.13", "3.14"]
OLDEST, NEWEST = PYTHONS[0], PYTHONS[-1]
ROOT = Path(__file__).parent

SHOW_VERSIONS = """
import matplotlib, numpy, scipy
print("numpy", numpy.__version__, "scipy", scipy.__version__, "matplotlib", matplotlib.__version__)
"""
CHECK_INSTALLED = """
import sys, selcald
if "site-packages" not in selcald.__file__:
    sys.exit(f"not the installed copy: {selcald.__file__}")
"""


def _uv_env(session: nox.Session) -> dict[str, str]:
    """Point uv (including `uv run` inside pre-commit hooks) at the session's venv."""
    return {"UV_PROJECT_ENVIRONMENT": session.virtualenv.location}


def _sync(session: nox.Session) -> None:
    """Install the project and dev tools exactly as pinned in uv.lock."""
    session.run_install(
        "uv", "sync", "--locked", f"--python={session.virtualenv.location}",
        env=_uv_env(session),
    )  # fmt: skip


@nox.session(python=NEWEST)
def lint(session: nox.Session) -> None:
    """pre-commit hooks on all files: whitespace, YAML/TOML, ruff, ruff format."""
    _sync(session)
    # mypy has its own session so it can run on several Pythons.
    env = {**_uv_env(session), "SKIP": "mypy"}
    session.run("pre-commit", "run", "--all-files", "--show-diff-on-failure", env=env)


@nox.session(python=[OLDEST, NEWEST])
def typecheck(session: nox.Session) -> None:
    """mypy --strict on src/ and test/ (oldest and newest Python: stubs differ)."""
    _sync(session)
    session.run("mypy", *session.posargs)


@nox.session(python=PYTHONS)
def tests(session: nox.Session) -> None:
    """pytest with the locked dependencies. Extra arguments go to pytest."""
    _sync(session)
    session.run("pytest", *session.posargs)


@nox.session(python=OLDEST)
def tests_lowest(session: nox.Session) -> None:
    """pytest with the oldest dependency versions pyproject.toml allows."""
    session.install("--resolution=lowest-direct", "-e", ".", "pytest>=8")
    session.run("python", "-c", SHOW_VERSIONS)
    session.run("pytest", *session.posargs)


@nox.session(python=NEWEST)
def build(session: nox.Session) -> None:
    """Build the sdist and wheel, then install the wheel alone and run the CLI."""
    dist = ROOT / "dist"
    shutil.rmtree(dist, ignore_errors=True)
    session.run("uv", "build", "--out-dir", str(dist), external=True)
    (wheel,) = dist.glob("*.whl")
    session.install(str(wheel))
    session.chdir(session.create_tmp())  # make sure the installed copy is used, not src/
    session.run("selcald", "--version")
    session.run("selcald", "analyze", str(ROOT / "test/live/abcd1.wav"), "--no-plot", silent=True)
    session.run("python", "-c", CHECK_INSTALLED)
    built = sorted([*dist.glob("*.whl"), *dist.glob("*.tar.gz")])
    session.log(f"Built: {', '.join(p.name for p in built)}")
