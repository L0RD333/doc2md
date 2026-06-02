from bs4 import BeautifulSoup
import markdownify
from doc2md.exceptions import ConversionError


def convert(path: str) -> str:
    """Strip scripts/styles from HTML and convert to Markdown."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
        soup = BeautifulSoup(raw, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()
        return markdownify.markdownify(str(soup), heading_style="ATX")
    except Exception as exc:
        raise ConversionError(f"HTML conversion failed: {exc}") from exc
