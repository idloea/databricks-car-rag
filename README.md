# databricks-car-rag

## Development

This project uses [uv](https://docs.astral.sh/uv/) for Python and dependency management.

```bash
uv sync
uv run python --version
```

The project uses Python 3.12 as specified in `.python-version`.

## Tests

Sync development and test dependencies, then run the local test suite:

```bash
uv sync --group test
uv run --group test pytest
```

Run tests with a terminal coverage report:

```bash
uv run --group test pytest --cov --cov-report=term-missing
```

Install the commit-time quality checks once per checkout:

```bash
uv run pre-commit install
```

Ruff linting and formatting checks run automatically before commits. They can also be run manually:

```bash
uv run ruff check .
uv run ruff format --check .
```

Pre-commit also checks for secrets (using an audited
`.secrets.baseline`), security issues, large files, private keys, merge
conflict markers, debug statements, malformed YAML/TOML/JSON, whitespace,
line endings, and spelling. Run the complete set manually with:

```bash
uv run pre-commit run --all-files
```

If detect-secrets reports an intentional non-secret (for example a fixture
placeholder), audit and update `.secrets.baseline` rather than disabling the
secret check:

```bash
uv run detect-secrets scan --exclude-files '(^|/)(\.git|\.venv)/' > .secrets.baseline
uv run detect-secrets audit .secrets.baseline
```
