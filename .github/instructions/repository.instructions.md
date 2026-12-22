---
applyTo: "**"
---

# Repository structure instructions

- `src/` contains Python application and Databricks job code.
- `tests/` contains pytest tests.
- `scripts/` contains repository automation and secret-detection code.
- `data/` contains source owner-manual PDFs; do not modify them unless the task
  explicitly requires source changes.
- `databricks.yaml` is the Databricks Asset Bundle definition.
- `pyproject.toml` and `uv.lock` are the Python dependency manifests.
- `.github/workflows/` contains deployment automation.
- Keep plans and user-facing run instructions in repository documentation, not
  temporary planning files under the repository.
- Make precise, scoped changes. Do not refactor unrelated code or fix unrelated
  pre-existing issues.
- Read relevant existing code and tests before editing. Preserve established
  patterns and public behavior unless the request requires a change.
- Prefer repository tools and existing commands over ad hoc scripts.
- Before finishing a code task:
  1. Run focused tests for changed behavior.
  2. Run the relevant pytest suite.
  3. Run Ruff lint and formatting checks.
  4. Run bundle validation for Databricks/bundle changes.
  5. Run relevant pre-commit checks or explain unavailable checks.
  6. Review the final diff for secrets, unrelated changes, generated artifacts,
     and accidental source-PDF modifications.
