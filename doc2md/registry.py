from typing import Callable
from doc2md.exceptions import UnsupportedFormat
from doc2md.converters import pdf, docx, xlsx, pptx, html, csv_conv, text

CONVERTERS: dict[str, Callable[[str], str]] = {
    "pdf":  pdf.convert,
    "docx": docx.convert,
    "xlsx": xlsx.convert,
    "pptx": pptx.convert,
    "html": html.convert,
    "csv":  csv_conv.convert,
    "txt":  text.convert,
    "md":   text.convert,
}


def get_converter(type_key: str) -> Callable[[str], str]:
    """Return the converter for a type key, or raise UnsupportedFormat."""
    try:
        return CONVERTERS[type_key]
    except KeyError:
        raise UnsupportedFormat(f"No converter for format: '{type_key}'")
