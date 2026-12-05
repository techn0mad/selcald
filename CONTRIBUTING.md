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
uv run --locked nox                   # everything CI runs (Python 3.11–3.14 are fetched if missing)
uv run --locked nox -l                # list the sessions
uv run --locked nox -s lint           # pre-commit hooks: whitespace, ruff, ruff format, workflow lint
uv run --locked nox -s typecheck      # mypy --strict on Python 3.11 and 3.14
uv run --locked nox -s tests-3.12     # pytest on one Python
uv run --locked nox -s tests_lowest   # pytest with the oldest dependency versions allowed
uv run --locked nox -s build          # build sdist + wheel, install the wheel, run `selcald`
uv run --locked nox -s tests-3.13 -- -k cli -x   # arguments after -- go to pytest (or mypy)
```

For quick iteration in your own environment:

```sh
uv run pytest
uv run mypy
uv run pre-commit run --all-files
```

| CI job                         | Local command                  |
|--------------------------------|--------------------------------|
| `lint`                         | `uv run --locked nox -s lint`           |
| `typecheck (3.11)`             | `uv run --locked nox -s typecheck-3.11` |
| `tests (3.12, ubuntu-latest)`  | `uv run --locked nox -s tests-3.12`     |
| `tests (lowest dependencies)`  | `uv run --locked nox -s tests_lowest`   |
| `build`                        | `uv run --locked nox -s build`          |

`--locked` makes a `uv.lock` that doesn't match `pyproject.toml` an error, as in CI;
after changing dependencies run `uv lock` and commit the result. The project
requires uv 0.13.x (`[tool.uv] required-version`), the same series CI uses.

CI also runs the test sessions on macOS. Session virtualenvs live in `.nox/` and are
reused between runs (`uv sync --locked` keeps them matching `uv.lock`), except
`tests_lowest`, which always starts fresh.

actionlint checks shell snippets in workflows with
[shellcheck](https://www.shellcheck.net/) when it's on `PATH`, as it is on CI
runners; install it locally for the same coverage.
