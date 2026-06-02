import pdfplumber
from doc2md.exceptions import ConversionError


def _rows_to_md_table(rows: list[list]) -> str:
    if not rows:
        return ""
    header = [str(c or "") for c in rows[0]]
    sep = ["---"] * len(header)
    body = [[str(c or "") for c in row] for row in rows[1:]]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for row in body:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def convert(path: str) -> str:
    """Extract text (and tables) from a text-based PDF and return as Markdown."""
    try:
        parts: list[str] = []
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages, 1):
                text = page.extract_text() or ""
                tables = page.extract_tables() or []
                if text:
                    parts.append(text)
                for table in tables:
                    md_table = _rows_to_md_table(table)
                    if md_table:
                        parts.append(md_table)
        joined = "\n\n".join(parts).strip()
        if not joined:
            return "<!-- No extractable text: PDF may be scanned -->"
        return joined
    except Exception as exc:
        raise ConversionError(f"PDF conversion failed: {exc}") from exc
