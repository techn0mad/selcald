# Contributing

Development uses [uv](https://docs.astral.sh/uv/). Every check that CI runs is a
[nox](https://nox.thea.codes/) session in `noxfile.py`, and each GitHub Actions job
just runs one of them, so you can reproduce any CI result locally.

## Setup

```sh
uv sync                      # create .venv with the package and dev tools
uv run pre-commit install    # optional: run the lint hooks on every commit
```

## Running the checks

```sh
uv run nox                   # everything CI runs (Python 3.11–3.14 are fetched if missing)
uv run nox -l                # list the sessions
uv run nox -s lint           # pre-commit hooks: whitespace, ruff, ruff format, workflow lint
uv run nox -s typecheck      # mypy --strict on Python 3.11 and 3.14
uv run nox -s tests-3.12     # pytest on one Python
uv run nox -s tests_lowest   # pytest with the oldest dependency versions allowed
uv run nox -s build          # build sdist + wheel, install the wheel, run `selcald`
uv run nox -s tests-3.13 -- -k cli -x   # arguments after -- go to pytest (or mypy)
```

For quick iteration in your own environment:

```sh
uv run pytest
uv run mypy
uv run pre-commit run --all-files
```

| CI job                         | Local command                  |
|--------------------------------|--------------------------------|
| `lint`                         | `uv run nox -s lint`           |
| `typecheck (3.11)`             | `uv run nox -s typecheck-3.11` |
| `tests (3.12, ubuntu-latest)`  | `uv run nox -s tests-3.12`     |
| `tests (lowest dependencies)`  | `uv run nox -s tests_lowest`   |
| `build`                        | `uv run nox -s build`          |

CI also runs the test sessions on macOS. Session virtualenvs live in `.nox/` and are
reused between runs; `uv sync --locked` keeps them matching `uv.lock`.
