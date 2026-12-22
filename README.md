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

## Databricks Asset Bundles

The repository includes [databricks.yaml](databricks.yaml) for the
`dbc-f9075b16-9688.cloud.databricks.com` workspace. Replace `<DATABRICKS_PROFILE>`
with the name of the Databricks CLI profile configured for this workspace:

```bash
databricks bundle validate --profile <DATABRICKS_PROFILE>
databricks bundle deploy --profile <DATABRICKS_PROFILE>
databricks bundle run databricks_car_rag --profile <DATABRICKS_PROFILE>
```

The bundle has `dev`, `acc`, and `prd` targets mapped to
`car_rag_dev`, `car_rag_acc`, and `car_rag_prd`, respectively:

```bash
databricks bundle validate --profile <DATABRICKS_PROFILE> --target dev
databricks bundle validate --profile <DATABRICKS_PROFILE> --target acc
databricks bundle validate --profile <DATABRICKS_PROFILE> --target prd
databricks bundle deploy --profile <DATABRICKS_PROFILE> --target dev
```

The three catalogs should exist in Unity Catalog before deployed resources use
them. They are now available as `car_rag_dev`, `car_rag_acc`, and `car_rag_prd`.

## GitHub deployments

ACC and PRD deployments must be handled by
[`.github/workflows/databricks-deploy.yml`](.github/workflows/databricks-deploy.yml)
using a Databricks OAuth service principal:

- Pushes to `main` deploy ACC.
- Published GitHub releases deploy PRD.
- The workflow can also be dispatched for an explicit `acc` or `prd` target.

Configure these secrets on the GitHub repository or on the `acc` and `prd`
deployment environments:

- `DATABRICKS_CLIENT_ID`
- `DATABRICKS_CLIENT_SECRET`

The service principal must be added to the Databricks workspace, granted
access to `/Shared`, and granted the Unity Catalog privileges needed for the
`car_rag_acc` and `car_rag_prd` catalogs. Configure required reviewers and
branch/release restrictions on the GitHub `acc` and `prd` environments.

The workspace has separate service principals for the ACC and PRD deployments.
Grant each principal the Unity Catalog privileges required for its target
catalog, such as `USE_CATALOG` and `CREATE_SCHEMA`. Store each principal's
OAuth credentials as environment secrets on the corresponding GitHub
environment. Repository secrets cannot be created from this setup without the
secret values.

Configure environment-specific secrets if ACC and PRD use different service
principals. For a shared service principal, repository secrets can be used.

ACC and PRD should not be deployed manually with a user profile. The bundle
uses `/Workspace/Shared` for their pipeline-owned root paths; restrict access
to those folders/principals and Unity Catalog objects as appropriate for the
deployment's security requirements.

Alternatively, select the profile for the current shell:

```bash
export DATABRICKS_CONFIG_PROFILE=<DATABRICKS_PROFILE>
databricks bundle validate
databricks bundle deploy
databricks bundle run databricks_car_rag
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
