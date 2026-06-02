import mammoth
from doc2md.exceptions import ConversionError


def convert(path: str) -> str:
    """Convert a .docx file to Markdown via mammoth."""
    try:
        with open(path, "rb") as fh:
            result = mammoth.convert_to_markdown(fh)
        return result.value
    except Exception as exc:
        raise ConversionError(f"DOCX conversion failed: {exc}") from exc
