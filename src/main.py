"""Databricks job entry point for owner-manual ingestion."""

import argparse


def parse_args() -> argparse.Namespace:
    """Parse the Databricks job arguments.

    Returns:
        Parsed command-line arguments.

    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--source-dir", default="./data")
    parser.add_argument("--embedding-endpoint", default="")
    parser.add_argument("--vector-search-endpoint", default="")
    parser.add_argument("--vector-index-name", default="")
    parser.add_argument("--faiss-output-dir", default="")
    return parser.parse_args()


def main() -> None:
    """Run the bronze/silver/gold owner-manual pipeline.

    Returns:
        None.

    """
    args = parse_args()
    try:
        from owners_manual_ingestion import run_ingestion
    except ImportError:
        from src.owners_manual_ingestion import run_ingestion

    run_ingestion(
        catalog=args.catalog,
        source_dir=args.source_dir,
        embedding_endpoint=args.embedding_endpoint,
        vector_search_endpoint=args.vector_search_endpoint,
        vector_index_name=args.vector_index_name,
        faiss_output_dir=args.faiss_output_dir,
    )


if __name__ == "__main__":
    main()
