import argparse
import os
import sys

from doc2md.detector import detect_type
from doc2md.exceptions import Doc2MdError, UnsupportedFormat
from doc2md.registry import get_converter
from doc2md.writer import write_markdown

_SUPPORTED_EXTENSIONS = {
    ".pdf", ".docx", ".xlsx", ".pptx",
    ".html", ".htm", ".csv", ".txt", ".md",
}


def _gather_targets(input_path: str, recursive: bool) -> list[str]:
    if os.path.isfile(input_path):
        return [input_path]
    targets: list[str] = []
    walk = os.walk(input_path) if recursive else [(input_path, [], os.listdir(input_path))]
    for root, _dirs, files in walk:
        for name in files:
            if os.path.splitext(name)[1].lower() in _SUPPORTED_EXTENSIONS:
                targets.append(os.path.join(root, name))
    return sorted(targets)


def _interactive_mode() -> None:
    """Fallback when double-clicked with no arguments."""
    print("=" * 55)
    print("  doc2md — Document to Markdown Converter")
    print("=" * 55)
    print("Supported: PDF, DOCX, XLSX, PPTX, HTML, CSV, TXT, MD")
    print()
    raw = input("Drag & drop a file/folder here (or type the path):\n> ").strip().strip('"')
    if not raw:
        print("No path entered. Exiting.")
        input("\nPress Enter to close...")
        return

    out_raw = input("\nOutput folder (leave blank = same folder as source):\n> ").strip().strip('"')
    out_dir = out_raw if out_raw else None

    recurse = input("\nSearch sub-folders too? (y/N): ").strip().lower() == "y"

    print()
    _run(raw, out_dir, recurse, verbose=True)
    input("\nPress Enter to close...")


def _run(input_path: str, output: str | None, recursive: bool, verbose: bool) -> None:
    if not os.path.exists(input_path):
        print(f"[ERROR] Path does not exist: {input_path}")
        return

    targets = _gather_targets(input_path, recursive)
    if not targets:
        print("No supported files found.")
        return

    converted, failed = 0, 0
    for path in targets:
        try:
            type_key = detect_type(path)
            converter = get_converter(type_key)
            md = converter(path)
            out = write_markdown(md, path, output)
            converted += 1
            if verbose:
                print(f"[OK]   {path}\n    -> {out}")
        except UnsupportedFormat as exc:
            failed += 1
            print(f"[SKIP] {path}: {exc}")
        except Doc2MdError as exc:
            failed += 1
            print(f"[FAIL] {path}: {exc}")

    print(f"\nDone. {converted} converted, {failed} failed.")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="doc2md",
        description="Convert documents (PDF, DOCX, XLSX, PPTX, HTML, CSV, TXT) to Markdown.",
    )
    parser.add_argument("input", help="File or folder to convert.")
    parser.add_argument("-o", "--output", default=None,
                        help="Output folder.")
    parser.add_argument("-r", "--recursive", action="store_true",
                        help="Recurse into sub-folders.")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Print per-file progress.")
    return parser.parse_args()


def main() -> None:
    # Double-clicked with no arguments → interactive prompt
    if len(sys.argv) == 1:
        _interactive_mode()
        return

    args = _parse_args()
    _run(args.input, args.output, args.recursive, args.verbose)


if __name__ == "__main__":
    main()
