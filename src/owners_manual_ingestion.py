"""Bronze/silver/gold ingestion pipeline for owner manuals."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Iterable

SOURCE_SPECS = {
    "polo": {
        "source_name": "Manual-Polo.pdf",
        "manufacturer": "Volkswagen",
        "model": "Polo",
        "language": "en",
        "edition": "2022",
    },
    "fabia": {
        "source_name": "Skoda Fabia-Owners-Manual.pdf",
        "manufacturer": "Skoda",
        "model": "Fabia",
        "language": "en",
        "edition": "2011",
    },
}


@dataclass(frozen=True)
class ExtractedPage:
    """One extracted PDF page.

    Attributes:
        page_number: One-based PDF page number.
        text: Native text extracted from the page.

    """

    page_number: int
    text: str


@dataclass(frozen=True)
class ManualChunk:
    """One retrieval-ready chunk before embedding.

    Attributes:
        chunk_id: Deterministic identifier for the chunk.
        source_id: Identifier for the source manual.
        source_name: Source PDF file name.
        manufacturer: Manual manufacturer.
        model: Vehicle model described by the manual.
        language: Manual language.
        edition: Manual edition or year.
        heading_path: Lightweight heading associated with the chunk.
        page_start: First PDF page represented by the chunk.
        page_end: Last PDF page represented by the chunk.
        chunk_text: Retrieval-ready chunk text.
        chunk_ordinal: Chunk position within the source ingestion.

    """

    chunk_id: str
    source_id: str
    source_name: str
    manufacturer: str
    model: str
    language: str
    edition: str
    heading_path: str
    page_start: int
    page_end: int
    chunk_text: str
    chunk_ordinal: int


def sha256_bytes(data: bytes) -> str:
    """Return a SHA-256 digest for bytes.

    Args:
        data: Bytes to hash.

    Returns:
        Hexadecimal SHA-256 digest.

    """
    return hashlib.sha256(data).hexdigest()


def normalize_text(text: str) -> str:
    """Normalize extracted PDF text without removing meaningful content.

    Args:
        text: Extracted text to normalize.

    Returns:
        Normalized text.

    """
    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def clean_page_text(text: str) -> tuple[str, list[str]]:
    """Clean page text while preserving warnings and tables.

    Args:
        text: Extracted page text.

    Returns:
        A tuple containing cleaned text and extraction warnings.

    """
    warnings: list[str] = []
    lines = normalize_text(text).splitlines()
    cleaned: list[str] = []
    repeated_patterns = (
        r"^owner.?s manual$",
        r"^\d+\s*$",
        r"^table of contents$",
    )
    for line in lines:
        stripped = line.strip()
        if not stripped:
            cleaned.append("")
            continue
        if any(
            re.search(pattern, stripped, flags=re.I) for pattern in repeated_patterns
        ):
            continue
        cleaned.append(stripped)
    cleaned_text = normalize_text("\n".join(cleaned))
    if not cleaned_text:
        warnings.append("page has no extractable text")
    return cleaned_text, warnings


def extract_pdf_pages(
    pdf_path: str | Path, pdf_bytes: bytes | None = None
) -> list[ExtractedPage]:
    """Extract pages with native text extraction.

    Args:
        pdf_path: Path to the PDF. Used to read bytes when ``pdf_bytes`` is not
            supplied.
        pdf_bytes: Optional already-loaded PDF bytes.

    Returns:
        Extracted PDF pages in one-based page-number order.

    Raises:
        RuntimeError: If pypdf is unavailable or a page cannot be extracted.

    """
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required to extract PDF pages") from exc

    if pdf_bytes is None:
        pdf_bytes = Path(pdf_path).read_bytes()
    reader = PdfReader(BytesIO(pdf_bytes))
    pages: list[ExtractedPage] = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as exc:
            text = ""
            raise RuntimeError(f"failed to extract page {page_number}: {exc}") from exc
        pages.append(ExtractedPage(page_number=page_number, text=text))
    return pages


def _looks_like_heading(line: str) -> bool:
    """Check whether a text line is likely to be a heading.

    Args:
        line: Text line to evaluate.

    Returns:
        True when the line appears to be a heading, otherwise False.

    """
    stripped = line.strip()
    if not stripped or len(stripped) > 100:
        return False
    if stripped.endswith(":"):
        return True
    letters = [char for char in stripped if char.isalpha()]
    return (
        bool(letters) and sum(char.isupper() for char in letters) / len(letters) > 0.8
    )


def heading_for_text(text: str) -> str:
    """Infer a heading path from the first plausible heading.

    Args:
        text: Page or chunk text.

    Returns:
        Lightweight heading, or an empty string when no heading is found.

    """
    for line in text.splitlines()[:8]:
        if _looks_like_heading(line):
            return normalize_text(line).rstrip(":")
    return ""


def split_text(text: str, max_words: int = 900, overlap_words: int = 120) -> list[str]:
    """Split text into overlapping word-bounded chunks.

    Args:
        text: Text to split.
        max_words: Maximum words per chunk.
        overlap_words: Number of words reused at the end of one chunk and the
            beginning of the next chunk.

    Returns:
        Text chunks, or an empty list when the input contains no words.

    """
    words = text.split()
    if not words:
        return []
    if len(words) <= max_words:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + max_words, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = max(0, end - overlap_words)
    return chunks


def chunk_pages(
    *,
    source_id: str,
    source_spec: dict[str, str],
    pages: Iterable[ExtractedPage],
) -> list[ManualChunk]:
    """Create deterministic retrieval chunks from cleaned pages.

    Args:
        source_id: Identifier for the source manual.
        source_spec: Source metadata.
        pages: Extracted pages to chunk.

    Returns:
        Retrieval-ready chunks with source and page provenance.

    """
    chunks: list[ManualChunk] = []
    ordinal = 0
    for page in pages:
        cleaned, _ = clean_page_text(page.text)
        if not cleaned:
            continue
        heading = heading_for_text(cleaned)
        for piece in split_text(cleaned):
            chunk_id = f"{source_id}:{page.page_number}:{ordinal:04d}"
            chunks.append(
                ManualChunk(
                    chunk_id=chunk_id,
                    source_id=source_id,
                    source_name=source_spec["source_name"],
                    manufacturer=source_spec["manufacturer"],
                    model=source_spec["model"],
                    language=source_spec["language"],
                    edition=source_spec["edition"],
                    heading_path=heading,
                    page_start=page.page_number,
                    page_end=page.page_number,
                    chunk_text=piece,
                    chunk_ordinal=ordinal,
                )
            )
            ordinal += 1
    return chunks


def source_files(source_dir: str | Path) -> list[tuple[str, dict[str, str], Path]]:
    """Resolve source specifications to files.

    Args:
        source_dir: Directory containing configured PDF files.

    Returns:
        Source identifier, metadata, and path tuples for files that exist.

    """
    root = Path(source_dir)
    return [
        (source_id, spec, root / spec["source_name"])
        for source_id, spec in SOURCE_SPECS.items()
        if (root / spec["source_name"]).exists()
    ]


def run_ingestion(
    *,
    catalog: str,
    source_dir: str,
    embedding_endpoint: str,
    vector_search_endpoint: str = "",
    vector_index_name: str = "",
    faiss_output_dir: str = "",
) -> None:
    """Run the Databricks bronze/silver/gold pipeline.

    Args:
        catalog: Unity Catalog catalog containing the owner-manual schema.
        source_dir: Directory containing configured PDF source files.
        embedding_endpoint: Databricks Serving endpoint used to create
            embeddings.
        vector_search_endpoint: Optional Vector Search endpoint name.
        vector_index_name: Optional Vector Search index name.
        faiss_output_dir: Optional application-managed FAISS output directory.

    Raises:
        RuntimeError: If required Databricks/PySpark capabilities or inputs are
            unavailable.

    """
    try:
        from pyspark.sql import SparkSession
    except ImportError as exc:
        raise RuntimeError(
            "run_ingestion must be executed in a Databricks/PySpark runtime"
        ) from exc

    spark = SparkSession.builder.getOrCreate()
    schema = "owners_manual"
    fq_schema = f"`{catalog}`.`{schema}`"
    spark.sql(f"CREATE CATALOG IF NOT EXISTS `{catalog}`")
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {fq_schema}")

    bronze = f"{fq_schema}.`bronze_manual_documents`"
    silver = f"{fq_schema}.`silver_manual_pages`"
    gold = f"{fq_schema}.`gold_manual_chunks`"
    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {bronze} (
          source_id STRING,
          source_name STRING,
          manufacturer STRING,
          model STRING,
          language STRING,
          edition STRING,
          pdf_bytes BINARY,
          sha256 STRING,
          file_size_bytes BIGINT,
          page_count INT,
          source_uri STRING,
          ingest_run_id STRING,
          ingest_timestamp TIMESTAMP
        ) USING DELTA
        """
    )
    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {silver} (
          source_id STRING,
          source_name STRING,
          manufacturer STRING,
          model STRING,
          language STRING,
          edition STRING,
          page_number INT,
          extraction_method STRING,
          ocr_confidence DOUBLE,
          cleaned_text STRING,
          heading_hint STRING,
          extraction_warnings ARRAY<STRING>,
          sha256 STRING,
          ingest_run_id STRING,
          ingest_timestamp TIMESTAMP
        ) USING DELTA
        """
    )
    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {gold} (
          chunk_id STRING,
          source_id STRING,
          source_name STRING,
          manufacturer STRING,
          model STRING,
          language STRING,
          edition STRING,
          heading_path STRING,
          page_start INT,
          page_end INT,
          chunk_text STRING,
          chunk_ordinal INT,
          embedding ARRAY<DOUBLE>,
          embedding_model STRING,
          embedding_dimension INT,
          index_id STRING,
          ingest_run_id STRING,
          ingest_timestamp TIMESTAMP
        ) USING DELTA
        """
    )

    if not embedding_endpoint:
        raise RuntimeError("--embedding-endpoint is required to create gold embeddings")

    resolved = source_files(source_dir)
    if not resolved:
        raise RuntimeError(f"No configured owner manuals found under {source_dir}")

    ingest_run_id = str(uuid.uuid4())
    from datetime import datetime, timezone

    ingest_timestamp = datetime.now(timezone.utc)
    bronze_rows = []
    silver_rows = []
    all_chunks: list[ManualChunk] = []
    for source_id, spec, path in resolved:
        pdf_bytes = path.read_bytes()
        pdf_sha = sha256_bytes(pdf_bytes)
        pages = extract_pdf_pages(path, pdf_bytes)
        bronze_rows.append(
            {
                "source_id": source_id,
                "source_name": spec["source_name"],
                "manufacturer": spec["manufacturer"],
                "model": spec["model"],
                "language": spec["language"],
                "edition": spec["edition"],
                "pdf_bytes": pdf_bytes,
                "sha256": pdf_sha,
                "file_size_bytes": len(pdf_bytes),
                "page_count": len(pages),
                "source_uri": str(path),
                "ingest_run_id": ingest_run_id,
                "ingest_timestamp": ingest_timestamp,
            }
        )
        for page in pages:
            cleaned, warnings = clean_page_text(page.text)
            silver_rows.append(
                {
                    "source_id": source_id,
                    "source_name": spec["source_name"],
                    "manufacturer": spec["manufacturer"],
                    "model": spec["model"],
                    "language": spec["language"],
                    "edition": spec["edition"],
                    "page_number": page.page_number,
                    "extraction_method": "native_text",
                    "ocr_confidence": None,
                    "cleaned_text": cleaned,
                    "heading_hint": heading_for_text(cleaned),
                    "extraction_warnings": warnings,
                    "sha256": pdf_sha,
                    "ingest_run_id": ingest_run_id,
                    "ingest_timestamp": ingest_timestamp,
                }
            )
        all_chunks.extend(
            chunk_pages(source_id=source_id, source_spec=spec, pages=pages)
        )

    source_ids = [source_id for source_id, _, _ in resolved]
    in_list = ", ".join(
        "'" + source_id.replace("'", "''") + "'" for source_id in source_ids
    )

    bronze_df = spark.createDataFrame(bronze_rows)
    spark.sql(f"DELETE FROM {bronze} WHERE source_id IN ({in_list})")
    bronze_df.write.format("delta").mode("append").saveAsTable(bronze)

    silver_df = spark.createDataFrame(silver_rows)
    spark.sql(f"DELETE FROM {silver} WHERE source_id IN ({in_list})")
    silver_df.write.format("delta").mode("append").saveAsTable(silver)

    embeddings = embed_chunks(
        embedding_endpoint, [chunk.chunk_text for chunk in all_chunks]
    )
    if not embeddings:
        raise RuntimeError("Embedding endpoint returned no vectors")
    if any(len(vector) != len(embeddings[0]) for vector in embeddings):
        raise RuntimeError("Embedding endpoint returned inconsistent vector dimensions")

    dimension = len(embeddings[0])
    gold_rows = []
    for chunk, vector in zip(all_chunks, embeddings, strict=True):
        gold_rows.append(
            {
                "chunk_id": chunk.chunk_id,
                "source_id": chunk.source_id,
                "source_name": chunk.source_name,
                "manufacturer": chunk.manufacturer,
                "model": chunk.model,
                "language": chunk.language,
                "edition": chunk.edition,
                "heading_path": chunk.heading_path,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "chunk_text": chunk.chunk_text,
                "chunk_ordinal": chunk.chunk_ordinal,
                "embedding": [float(value) for value in vector],
                "embedding_model": embedding_endpoint,
                "embedding_dimension": dimension,
                "index_id": vector_index_name or "",
                "ingest_run_id": ingest_run_id,
                "ingest_timestamp": ingest_timestamp,
            }
        )
    gold_df = spark.createDataFrame(gold_rows)
    spark.sql(f"DELETE FROM {gold} WHERE source_id IN ({in_list})")
    gold_df.write.format("delta").mode("append").saveAsTable(gold)

    if vector_search_endpoint and vector_index_name:
        create_vector_index(
            index_name=vector_index_name,
            endpoint_name=vector_search_endpoint,
            source_table=f"{catalog}.{schema}.gold_manual_chunks",
            dimension=dimension,
        )

    if faiss_output_dir:
        build_faiss_fallback(gold_df.collect(), faiss_output_dir)


def embed_chunks(
    endpoint_name: str, texts: list[str], batch_size: int = 32
) -> list[list[float]]:
    """Embed texts using a Databricks Serving endpoint.

    Args:
        endpoint_name: Databricks Serving endpoint name.
        texts: Text values to embed.
        batch_size: Maximum number of texts sent in each endpoint request.

    Returns:
        Embedding vectors in the same order as ``texts``.

    Raises:
        RuntimeError: If the SDK is unavailable or the endpoint request fails.

    """
    try:
        from databricks.sdk import WorkspaceClient
    except ImportError as exc:
        raise RuntimeError(
            "databricks-sdk is required to call a Serving endpoint"
        ) from exc

    workspace = WorkspaceClient()
    path = f"/api/2.0/serving-endpoints/{endpoint_name}/invocations"
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        payloads = ({"inputs": batch}, {"input": batch})
        response = None
        last_error = None
        for payload in payloads:
            try:
                response = workspace.api_client.do("POST", path, body=payload)
                break
            except Exception as exc:
                last_error = exc
        if response is None:
            raise RuntimeError(
                f"Serving endpoint {endpoint_name} request failed: {last_error}"
            )
        vectors.extend(parse_embedding_response(response))
    return vectors


def parse_embedding_response(response: object) -> list[list[float]]:
    """Parse common embedding Serving response shapes.

    Args:
        response: Decoded Serving endpoint response.

    Returns:
        Parsed embedding vectors.

    Raises:
        RuntimeError: If the response is not a recognized embedding shape.

    """
    if not isinstance(response, dict):
        raise RuntimeError(f"Unexpected embedding response: {type(response).__name__}")
    if "data" in response and isinstance(response["data"], list):
        vectors = []
        for item in response["data"]:
            if isinstance(item, dict) and "embedding" in item:
                vectors.append([float(value) for value in item["embedding"]])
            elif isinstance(item, list):
                vectors.append([float(value) for value in item])
        if vectors:
            return vectors
    for key in ("predictions", "outputs"):
        value = response.get(key)
        if isinstance(value, list) and value:
            if isinstance(value[0], list):
                return [[float(entry) for entry in vector] for vector in value]
            if isinstance(value[0], dict):
                for embedding_key in ("embedding", "embeddings", "data"):
                    nested = value[0].get(embedding_key)
                    if isinstance(nested, list):
                        if nested and isinstance(nested[0], list):
                            return [
                                [float(entry) for entry in vector] for vector in nested
                            ]
                        return [[float(entry) for entry in nested]]
    raise RuntimeError(f"Unrecognized embedding response: {json.dumps(response)[:500]}")


def create_vector_index(
    *,
    index_name: str,
    endpoint_name: str,
    source_table: str,
    dimension: int,
) -> None:
    """Create a direct-managed index when the workspace supports it.

    Args:
        index_name: Vector Search index name.
        endpoint_name: Vector Search endpoint name.
        source_table: Fully qualified source Delta table name.
        dimension: Embedding vector dimension.

    """
    from databricks.sdk import WorkspaceClient

    workspace = WorkspaceClient()
    body = {
        "name": index_name,
        "endpoint_name": endpoint_name,
        "primary_key": "chunk_id",
        "index_type": "DELTA_SYNC",
        "delta_sync_index_spec": {
            "source_table": source_table,
            "pipeline_type": "TRIGGERED",
            "embedding_vector_column": "embedding",
            "embedding_dimension": dimension,
        },
    }
    workspace.api_client.do("POST", "/api/2.0/vector-search/indexes", body=body)


def build_faiss_fallback(rows: list, output_dir: str) -> None:
    """Persist an application-managed FAISS index and mapping fallback.

    Args:
        rows: Gold rows containing chunk IDs and embedding vectors.
        output_dir: Directory in which to write the FAISS index and mapping.

    Raises:
        RuntimeError: If FAISS or NumPy is unavailable.

    """
    try:
        import faiss
        import numpy as np
    except ImportError as exc:
        raise RuntimeError(
            "faiss-cpu and numpy are required for --faiss-output-dir"
        ) from exc

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    vectors = np.asarray([row["embedding"] for row in rows], dtype="float32")
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(destination / "owners_manual.index"))
    mapping = [
        {
            "faiss_position": position,
            "chunk_id": row["chunk_id"],
            "source_id": row["source_id"],
            "page_start": row["page_start"],
            "page_end": row["page_end"],
        }
        for position, row in enumerate(rows)
    ]
    (destination / "chunk_mapping.json").write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
