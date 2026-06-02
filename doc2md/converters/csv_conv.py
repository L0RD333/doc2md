import csv
from doc2md.exceptions import ConversionError

_MAX_ROWS = 500


def convert(path: str) -> str:
    """Render a CSV file as a Markdown table (capped at 500 rows)."""
    try:
        with open(path, newline="", encoding="utf-8", errors="replace") as fh:
            reader = csv.reader(fh)
            rows = list(reader)
        if not rows:
            return "<!-- CSV is empty -->"
        header, *body = rows
        sep = ["---"] * len(header)
        truncated = len(body) > _MAX_ROWS
        body = body[:_MAX_ROWS]
        lines = [
            "| " + " | ".join(header) + " |",
            "| " + " | ".join(sep) + " |",
        ]
        for row in body:
            padded = row + [""] * (len(header) - len(row))
            lines.append("| " + " | ".join(padded) + " |")
        if truncated:
            lines.append(f"\n> Truncated to {_MAX_ROWS} rows.")
        return "\n".join(lines)
    except Exception as exc:
        raise ConversionError(f"CSV conversion failed: {exc}") from exc
