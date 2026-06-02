from pptx import Presentation
from doc2md.exceptions import ConversionError


def convert(path: str) -> str:
    """Convert each slide of a .pptx to a Markdown section."""
    try:
        prs = Presentation(path)
        parts: list[str] = []
        for i, slide in enumerate(prs.slides, 1):
            lines: list[str] = [f"## Slide {i}"]
            for shape in slide.shapes:
                if not shape.has_text_frame:
                    continue
                for para in shape.text_frame.paragraphs:
                    txt = para.text.strip()
                    if txt:
                        lines.append(f"- {txt}")
            parts.append("\n".join(lines))
        return "\n\n".join(parts) if parts else "<!-- Presentation has no text -->"
    except Exception as exc:
        raise ConversionError(f"PPTX conversion failed: {exc}") from exc
