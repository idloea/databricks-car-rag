---
applyTo: "**/*.py"
---

# Python instructions

- Target Python 3.12 and use repository Ruff formatting and lint conventions.
- The repository enables `E`, `F`, `I`, `ANN`, and `D`; it ignores `D203` and
  `D213`.
- Source modules and functions require docstrings. Tests are currently excluded
  from Ruff's docstring rules.
- Use Google-style docstrings for modules that need structured documentation,
  dataclasses, and functions. Include `Args`, `Returns`, `Attributes`, and
  `Raises` sections as applicable.
- Add type hints to function signatures and dataclass fields.
- Prefer narrow types, existing dataclasses/helpers, and pure/local functions
  that can be unit tested.
- Handle optional Databricks/PySpark imports explicitly and raise useful
  `RuntimeError` messages.
- Avoid broad exception handlers unless a narrow boundary is required and there
  is no more specific handling available.
- Use repository patterns for Databricks SDK calls, SQL identifiers, and table
  names. Construct catalog/schema/table identifiers safely.
- Do not assume Unity Catalog, managed Vector Search, Model Serving, or a
  specific Databricks Free Edition entitlement is available.
