import os


def write_markdown(markdown: str, source_path: str, out_dir: str | None = None) -> str:
    """Write markdown to a .md file beside the source, or into out_dir.

    Returns the path of the file written.
    """
    base = os.path.splitext(os.path.basename(source_path))[0] + ".md"
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        dest = os.path.join(out_dir, base)
    else:
        dest = os.path.join(os.path.dirname(os.path.abspath(source_path)), base)
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(markdown)
    return dest
