import os

_ALIASES: dict[str, str] = {"htm": "html"}
_SUPPORTED = {"pdf", "docx", "xlsx", "pptx", "html", "csv", "txt", "md"}


def detect_type(path: str) -> str:
    """Return a normalised type key from the file extension, or 'unsupported'."""
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    ext = _ALIASES.get(ext, ext)
    return ext if ext in _SUPPORTED else "unsupported"
