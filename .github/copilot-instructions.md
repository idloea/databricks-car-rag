# Databricks Car RAG repository instructions

This repository builds a Databricks RAG ingestion pipeline for vehicle owner
manual PDFs. Read relevant existing code and tests before changing related
behavior.

- Make precise, scoped changes; preserve existing behavior unless the request
  requires a change.
- Python 3.12 and UV are used for dependency and task management.
- The primary code locations are `src/`, `tests/`, `scripts/`, `data/`,
  `databricks.yaml`, `pyproject.toml`, and `uv.lock`.
- Use repository tools and existing patterns rather than ad hoc scripts.
- Never commit credentials, tokens, personal data, or secrets. Use
  environment variables or Databricks secrets and do not print secret values.
- Keep Databricks environment-specific values in bundle targets or parameters,
  not hard-coded in source.
- Use the most specific applicable instruction file from
  `.github/instructions/` for Python, UV/dependencies, tests, Databricks,
  and repository structure work.

## Validation

- Run focused tests first, then the relevant full pytest suite.
- Run `uv run ruff check .` and `uv run ruff format --check .`.
- Run Databricks bundle validation for Databricks/bundle changes.
- Run pre-commit checks or explain any check that could not be run.
- Review the final diff for secrets, unrelated changes, generated artifacts,
  and accidental source-PDF modifications.
