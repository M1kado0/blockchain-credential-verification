from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "synthetic-diploma.pdf"

LINES = [
    (24, 72, 700, "SYNTHETIC - NOT A REAL DIPLOMA"),
    (18, 72, 640, "Example University"),
    (18, 72, 600, "Computer Science"),
    (18, 72, 560, "2026"),
]


def _content() -> bytes:
    parts = []
    for size, x, y, text in LINES:
        parts.append(f"BT /F1 {size} Tf {x} {y} Td ({text}) Tj ET")
    return "\n".join(parts).encode("ascii")


def build_pdf() -> bytes:
    content = _content()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 5 0 R "
        b"/Resources << /Font << /F1 4 0 R >> >> >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(content)} >>\nstream\n".encode("ascii")
        + content
        + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
    xref_offset = len(out)
    size = len(objects) + 1
    out += f"xref\n0 {size}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode("ascii")
    out += (
        f"trailer\n<< /Size {size} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode("ascii")
    return bytes(out)


if __name__ == "__main__":
    OUTPUT.write_bytes(build_pdf())
