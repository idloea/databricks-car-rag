import sys
from pathlib import Path


def load_ingestion_module():
    src_path = Path(__file__).parents[1] / "src"
    sys.path.insert(0, str(src_path))
    import owners_manual_ingestion

    return owners_manual_ingestion


def test_normalize_text():
    module = load_ingestion_module()

    assert module.normalize_text("  Hello\r\n\r\n\r\nWorld  ") == "Hello\n\nWorld"


def test_chunk_pages_are_deterministic_and_provenance_is_preserved():
    module = load_ingestion_module()
    spec = module.SOURCE_SPECS["polo"]
    pages = [
        module.ExtractedPage(page_number=7, text="Introduction\nA test paragraph.")
    ]

    first = module.chunk_pages(source_id="polo", source_spec=spec, pages=pages)
    second = module.chunk_pages(source_id="polo", source_spec=spec, pages=pages)

    assert first == second
    assert len(first) == 1
    assert first[0].chunk_id == "polo:7:0000"
    assert first[0].page_start == 7
    assert first[0].page_end == 7


def test_source_files_resolve_both_repository_pdfs(tmp_path):
    module = load_ingestion_module()
    for spec in module.SOURCE_SPECS.values():
        (tmp_path / spec["source_name"]).write_bytes(b"pdf")

    resolved = module.source_files(tmp_path)

    assert {source_id for source_id, _, _ in resolved} == {"polo", "fabia"}


def test_parse_embedding_response():
    module = load_ingestion_module()

    vectors = module.parse_embedding_response(
        {"data": [{"embedding": [0.1, 0.2]}, {"embedding": [0.3, 0.4]}]}
    )

    assert vectors == [[0.1, 0.2], [0.3, 0.4]]
