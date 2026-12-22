---
applyTo: "tests/**"
---

# Testing instructions

- Use pytest for tests.
- Add focused tests for behavior introduced or changed. Tests should fail for
  missing behavior rather than restate constants or implementation details.
- Use temporary paths/data for filesystem tests and deterministic fixtures.
- Run the smallest relevant tests first and the full relevant suite when
  appropriate.
- Standard local commands:
  - `uv run --group test pytest`
  - `uv run --group test pytest --cov --cov-report=term-missing`
- Coverage configuration currently covers `scripts`; when changing `src/`,
  run targeted coverage and report uncovered changed code explicitly.
- Raising repository-wide coverage thresholds or changing coverage scope requires
  an explicit `pyproject.toml` change.
- Tests may rely on Databricks/PySpark only where the test environment explicitly
  provides those dependencies. Prefer pure/local tests for parsing and chunking
  logic.
- Do not claim tests pass unless the commands were run and the output was
  reviewed.
