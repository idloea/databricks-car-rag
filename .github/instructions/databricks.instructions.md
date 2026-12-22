---
applyTo: "databricks.yaml,.github/workflows/**,src/**/*.py"
---

# Databricks instructions

- Use Databricks Asset Bundles from `databricks.yaml` for deployable jobs and
  environment configuration.
- Preserve target mappings:
  - `dev` -> `car_rag_dev`
  - `acc` -> `car_rag_acc`
  - `prd` -> `car_rag_prd`
- For owner manuals, use `car_rag_{env}.owners_manual` for:
  - `bronze_manual_documents`
  - `silver_manual_pages`
  - `gold_manual_chunks`
- Bronze means immutable/source PDF data, silver means filtered/cleaned page
  data, and gold means retrieval-ready chunks/vectors. Keep these responsibilities
  distinct.
- Prefer managed Mosaic AI Vector Search only when availability and workspace
  requirements have been verified. Delta plus application-managed FAISS is a
  fallback, not managed Vector Search.
- Verify Unity Catalog, compute, Model Serving/embedding endpoints, and Vector
  Search availability before deployment or runtime assumptions.
- Do not deploy ACC/PRD manually for routine changes. Follow the repository
  workflows and environment/service-principal conventions.
- Validate bundles for the intended profile and target:
  - `databricks bundle validate --profile <DATABRICKS_PROFILE>`
- Do not print credentials, tokens, authorization headers, secret values,
  endpoint credentials, or sensitive workspace configuration in logs.
- Preserve source provenance, run IDs, source hashes, page ranges, extraction
  method, embedding model/dimension, and ingest timestamps.
