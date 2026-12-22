---
applyTo: "pyproject.toml,uv.lock,.python-version"
---

# UV instructions

- Use UV for environment, dependency, lint, test, and script execution.
- Preferred commands:
  - `uv sync`
  - `uv sync --group test`
  - `uv run python --version`
  - `uv run ruff check .`
  - `uv run ruff format .`
  - `uv run --group test pytest`
- Add dependencies to `pyproject.toml`, then update `uv.lock` with UV. Do not
  manually edit lockfile contents.
- Use dependency groups for development and test-only packages. Runtime
  dependencies belong in `[project].dependencies`.
- Keep bundle environment dependencies and project dependencies consistent;
  document why a dependency is needed in Databricks if it cannot be represented
  in the project environment.
- The project uses Python 3.12 as specified in `.python-version`.
