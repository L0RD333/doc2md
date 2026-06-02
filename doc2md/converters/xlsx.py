import openpyxl
from doc2md.exceptions import ConversionError


def _sheet_to_md(ws) -> str:
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return ""
    rows = [[str(c) if c is not None else "" for c in row] for row in rows]
    header, *body = rows
    sep = ["---"] * len(header)
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for row in body:
        # pad short rows to header width
        padded = row + [""] * (len(header) - len(row))
        lines.append("| " + " | ".join(padded) + " |")
    return "\n".join(lines)


def convert(path: str) -> str:
    """Convert each sheet of an .xlsx file to a Markdown table."""
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        parts: list[str] = []
        for ws in wb.worksheets:
            table = _sheet_to_md(ws)
            if table:
                parts.append(f"## {ws.title}\n\n{table}")
        return "\n\n".join(parts) if parts else "<!-- Workbook contains no data -->"
    except Exception as exc:
        raise ConversionError(f"XLSX conversion failed: {exc}") from exc
