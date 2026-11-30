"""Tests for PDF seeding, page-indexed extraction, and section-aware chunking."""

from pathlib import Path
from app.services.pdf_parser import PDFParserService, seed_sample_policies


def test_seed_and_parse_sample_policies(tmp_path: Path) -> None:
    seeded_files = seed_sample_policies(tmp_path)
    assert len(seeded_files) == 2
    for pdf_path in seeded_files:
        assert pdf_path.exists()

    parser = PDFParserService(chunk_size=450, chunk_overlap=80)
    pages, chunks = parser.parse_pdf_file(seeded_files[0], policy_id="msa_test")

    assert len(pages) == 4
    assert pages[0].page_number == 1
    assert len(chunks) >= 4
    for chunk in chunks:
        assert chunk.policy_id == "msa_test"
        assert chunk.page_number >= 1
        assert chunk.character_end > chunk.character_start
        assert chunk.clause_id
