from pathlib import Path

from scripts.make_synthetic_pdf import build_pdf

PDF_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic-diploma.pdf"


def test_pdf_has_header_and_trailer():
    pdf = build_pdf()
    assert pdf.startswith(b"%PDF-")
    assert pdf.rstrip().endswith(b"%%EOF")


def test_pdf_contains_synthetic_label():
    pdf = build_pdf()
    assert b"SYNTHETIC" in pdf
    assert b"NOT A REAL DIPLOMA" in pdf


def test_generator_is_deterministic():
    assert build_pdf() == build_pdf()


def test_committed_pdf_matches_generator():
    assert PDF_PATH.read_bytes() == build_pdf()
