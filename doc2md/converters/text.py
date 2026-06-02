from doc2md.exceptions import ConversionError


def convert(path: str) -> str:
    """Read a plain-text or .md file and return its content as-is."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError as exc:
        raise ConversionError(f"Cannot read file: {exc}") from exc
