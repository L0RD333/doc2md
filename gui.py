import os
import sys
import threading
import subprocess

import customtkinter as ctk
from tkinter import filedialog, messagebox

# Allow running as a script or frozen .exe
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from doc2md.detector import detect_type
from doc2md.exceptions import Doc2MdError, UnsupportedFormat
from doc2md.registry import get_converter
from doc2md.writer import write_markdown

_SUPPORTED_EXT = {".pdf", ".docx", ".xlsx", ".pptx", ".html", ".htm", ".csv", ".txt", ".md"}
_VERSION = "v1.0"
_AUTHOR = "Rahul Mehta"


# ─────────────────────────────────────────────────────────────────────────────
class Doc2MdApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title(f"doc2md {_VERSION}  —  Document to Markdown")
        self.geometry("820x660")
        self.minsize(700, 560)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._mode       = ctk.StringVar(value="file")
        self._input_path = ctk.StringVar()
        self._out_path   = ctk.StringVar()
        self._recursive  = ctk.BooleanVar(value=False)
        self._open_out   = ctk.BooleanVar(value=True)
        self._running    = False

        self._build_ui()
        self._log_line(f"doc2md {_VERSION} ready — select a file or folder to begin.", "info")

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        self._build_header()
        self._build_ribbon_input()
        self._build_ribbon_output()
        self._build_ribbon_actions()
        self._build_log()
        self._build_statusbar()

    # Header ──────────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = ctk.CTkFrame(self, height=58, corner_radius=0,
                           fg_color=("#1c2333", "#0d1117"))
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            hdr, text="  📄  doc2md",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#58a6ff",
        ).grid(row=0, column=0, padx=16, pady=10, sticky="w")

        ctk.CTkLabel(
            hdr, text="Convert any document to clean Markdown — offline & instant",
            font=ctk.CTkFont(size=11), text_color="#8b949e",
        ).grid(row=0, column=1, padx=4, pady=10, sticky="w")

        self._theme_btn = ctk.CTkButton(
            hdr, text="☀  Light", width=100, height=30,
            command=self._toggle_theme,
            fg_color="transparent", border_width=1, border_color="#30363d",
            hover_color="#21262d",
        )
        self._theme_btn.grid(row=0, column=2, padx=16, pady=10)

    # Ribbon 1: Input ─────────────────────────────────────────────────────────
    def _build_ribbon_input(self):
        r = ctk.CTkFrame(self, corner_radius=0, fg_color=("#f6f8fa", "#161b22"))
        r.grid(row=1, column=0, sticky="ew")
        r.grid_columnconfigure(3, weight=1)

        _lbl(r, "INPUT", col=0, row=0, span=6, pad_top=8)

        ctk.CTkRadioButton(
            r, text="Single file", variable=self._mode, value="file",
            command=self._on_mode_change,
        ).grid(row=1, column=0, padx=(16, 4), pady=(4, 10))

        ctk.CTkRadioButton(
            r, text="Folder", variable=self._mode, value="folder",
            command=self._on_mode_change,
        ).grid(row=1, column=1, padx=(0, 12), pady=(4, 10))

        ctk.CTkLabel(r, text="|", text_color="#30363d").grid(row=1, column=2, padx=4)

        self._input_entry = ctk.CTkEntry(
            r, textvariable=self._input_path,
            placeholder_text="Click Browse or drag & drop a file / folder here…",
            height=34,
        )
        self._input_entry.grid(row=1, column=3, padx=4, pady=(4, 10), sticky="ew")
        self._input_entry.bind("<Button-1>", lambda _e: None)

        ctk.CTkButton(
            r, text="Browse", width=90, height=34,
            command=self._browse_input,
        ).grid(row=1, column=4, padx=(4, 16), pady=(4, 10))

    # Ribbon 2: Output + Options ──────────────────────────────────────────────
    def _build_ribbon_output(self):
        r = ctk.CTkFrame(self, corner_radius=0, fg_color=("#edf2f7", "#0d1117"))
        r.grid(row=2, column=0, sticky="ew")
        r.grid_columnconfigure(1, weight=1)

        _lbl(r, "OUTPUT & OPTIONS", col=0, row=0, span=6, pad_top=8)

        ctk.CTkLabel(r, text="Save to:").grid(row=1, column=0, padx=(16, 4), pady=(4, 10))

        self._out_entry = ctk.CTkEntry(
            r, textvariable=self._out_path,
            placeholder_text="Leave blank → save beside each source file",
            height=34,
        )
        self._out_entry.grid(row=1, column=1, padx=4, pady=(4, 10), sticky="ew")

        ctk.CTkButton(
            r, text="Browse", width=90, height=34,
            command=self._browse_output,
        ).grid(row=1, column=2, padx=4, pady=(4, 10))

        self._recursive_cb = ctk.CTkCheckBox(
            r, text="Include sub-folders", variable=self._recursive, state="disabled",
        )
        self._recursive_cb.grid(row=1, column=3, padx=10, pady=(4, 10))

        ctk.CTkCheckBox(
            r, text="Open output when done", variable=self._open_out,
        ).grid(row=1, column=4, padx=(4, 16), pady=(4, 10))

    # Ribbon 3: Actions ───────────────────────────────────────────────────────
    def _build_ribbon_actions(self):
        r = ctk.CTkFrame(self, height=64, corner_radius=0,
                         fg_color=("#f0f4f8", "#161b22"))
        r.grid(row=3, column=0, sticky="ew")
        r.grid_columnconfigure(1, weight=1)

        self._convert_btn = ctk.CTkButton(
            r, text="▶   CONVERT", width=170, height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#238636", hover_color="#2ea043",
            command=self._start_conversion,
        )
        self._convert_btn.grid(row=0, column=0, padx=(16, 8), pady=11)

        self._file_count_lbl = ctk.CTkLabel(
            r, text="", font=ctk.CTkFont(size=11), text_color="#8b949e",
        )
        self._file_count_lbl.grid(row=0, column=1, padx=4, sticky="w")

        self._progress = ctk.CTkProgressBar(r, width=220, mode="indeterminate")
        self._progress.grid(row=0, column=2, padx=8, pady=11)
        self._progress.set(0)

        ctk.CTkButton(
            r, text="🗑  Clear log", width=120, height=42,
            command=self._clear_log,
            fg_color="transparent", border_width=1, border_color="#30363d",
            hover_color="#21262d",
        ).grid(row=0, column=3, padx=(4, 16), pady=11)

        # Update file count whenever input path changes
        self._input_path.trace_add("write", lambda *_: self._update_file_count())

    # Log area ────────────────────────────────────────────────────────────────
    def _build_log(self):
        frame = ctk.CTkFrame(self, corner_radius=8)
        frame.grid(row=4, column=0, sticky="nsew", padx=12, pady=(6, 4))
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)

        self._log = ctk.CTkTextbox(
            frame,
            font=ctk.CTkFont(family="Consolas", size=12),
            state="disabled",
            wrap="none",
            activate_scrollbars=True,
        )
        self._log.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)

    # Status bar ──────────────────────────────────────────────────────────────
    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, height=26, corner_radius=0,
                           fg_color=("#1c2333", "#0d1117"))
        bar.grid(row=5, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            bar,
            text=f"  © {_AUTHOR}  ·  All rights of this tool are with {_AUTHOR}  ·  doc2md {_VERSION}",
            font=ctk.CTkFont(size=10), text_color="#484f58",
        ).grid(row=0, column=0, sticky="w", padx=8, pady=3)

        self._status_lbl = ctk.CTkLabel(
            bar, text="Ready",
            font=ctk.CTkFont(size=10), text_color="#3fb950",
        )
        self._status_lbl.grid(row=0, column=1, sticky="e", padx=12, pady=3)

    # ── Interactions ──────────────────────────────────────────────────────────

    def _toggle_theme(self):
        if ctk.get_appearance_mode() == "Dark":
            ctk.set_appearance_mode("light")
            self._theme_btn.configure(text="🌙  Dark")
        else:
            ctk.set_appearance_mode("dark")
            self._theme_btn.configure(text="☀  Light")

    def _on_mode_change(self):
        self._input_path.set("")
        if self._mode.get() == "folder":
            self._recursive_cb.configure(state="normal")
        else:
            self._recursive_cb.configure(state="disabled")
            self._recursive.set(False)

    def _browse_input(self):
        if self._mode.get() == "file":
            path = filedialog.askopenfilename(
                title="Select a document",
                filetypes=[
                    ("Supported documents",
                     "*.pdf *.docx *.xlsx *.pptx *.html *.htm *.csv *.txt *.md"),
                    ("All files", "*.*"),
                ],
            )
        else:
            path = filedialog.askdirectory(title="Select a folder")
        if path:
            self._input_path.set(path)

    def _browse_output(self):
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self._out_path.set(path)

    def _clear_log(self):
        self._log.configure(state="normal")
        self._log.delete("1.0", "end")
        self._log.configure(state="disabled")

    def _update_file_count(self):
        path = self._input_path.get().strip()
        if not path or not os.path.exists(path):
            self._file_count_lbl.configure(text="")
            return
        targets = self._gather_targets(path)
        n = len(targets)
        self._file_count_lbl.configure(
            text=f"{n} file{'s' if n != 1 else ''} ready to convert"
        )

    def _gather_targets(self, input_path: str) -> list[str]:
        if os.path.isfile(input_path):
            return [input_path]
        targets = []
        recursive = self._recursive.get()
        walk = os.walk(input_path) if recursive else [
            (input_path, [], os.listdir(input_path))
        ]
        for root, _dirs, files in walk:
            for name in files:
                if os.path.splitext(name)[1].lower() in _SUPPORTED_EXT:
                    targets.append(os.path.join(root, name))
        return sorted(targets)

    # ── Conversion ────────────────────────────────────────────────────────────

    def _start_conversion(self):
        if self._running:
            return
        path = self._input_path.get().strip()
        if not path:
            messagebox.showwarning("No input selected",
                                   "Please select a file or folder first.")
            return
        if not os.path.exists(path):
            messagebox.showerror("Path not found",
                                 f"Cannot find:\n{path}")
            return

        self._running = True
        self._convert_btn.configure(state="disabled", text="⏳  Converting…")
        self._progress.start()
        self._status_lbl.configure(text="Converting…", text_color="#e3b341")
        threading.Thread(target=self._convert_thread, daemon=True).start()

    def _convert_thread(self):
        input_path = self._input_path.get().strip()
        out_dir    = self._out_path.get().strip() or None

        targets = self._gather_targets(input_path)
        if not targets:
            self._post(self._log_line, "No supported files found.", "skip")
            self._post(self._finish, 0, 0, out_dir)
            return

        self._post(self._log_line,
                   f"Starting — {len(targets)} file(s) to convert.", "info")
        self._post(self._log_line, "─" * 60, "dim")

        converted, failed, last_out = 0, 0, None
        for path in targets:
            try:
                type_key  = detect_type(path)
                converter = get_converter(type_key)
                md        = converter(path)
                out       = write_markdown(md, path, out_dir)
                last_out  = out
                converted += 1
                self._post(self._log_line,
                           f"[OK]   {os.path.basename(path)}  →  {out}", "ok")
            except UnsupportedFormat as exc:
                failed += 1
                self._post(self._log_line,
                           f"[SKIP] {os.path.basename(path)}: {exc}", "skip")
            except Doc2MdError as exc:
                failed += 1
                self._post(self._log_line,
                           f"[FAIL] {os.path.basename(path)}: {exc}", "fail")

        self._post(self._finish, converted, failed, out_dir or
                   (os.path.dirname(targets[0]) if targets else None))

    def _finish(self, converted: int, failed: int, out_dir):
        self._progress.stop()
        self._progress.set(1 if converted else 0)
        self._running = False
        self._convert_btn.configure(state="normal", text="▶   CONVERT")

        self._log_line("─" * 60, "dim")
        summary = f"Done — {converted} converted, {failed} failed."
        self._log_line(summary, "ok" if failed == 0 else "skip")

        color = "#3fb950" if failed == 0 else "#e3b341"
        self._status_lbl.configure(text=summary, text_color=color)

        if self._open_out.get() and out_dir and os.path.isdir(out_dir):
            subprocess.Popen(["explorer", os.path.normpath(out_dir)])

    # ── Utilities ─────────────────────────────────────────────────────────────

    def _post(self, fn, *args):
        """Thread-safe call to a UI function."""
        self.after(0, lambda: fn(*args))

    def _log_line(self, text: str, tag: str = "normal"):
        palette = {
            "ok":   "#3fb950",
            "fail": "#f85149",
            "skip": "#e3b341",
            "info": "#79c0ff",
            "dim":  "#484f58",
        }
        self._log.configure(state="normal")
        self._log.insert("end", text + "\n")
        if tag in palette:
            end  = self._log.index("end-1c")
            start = self._log.index(f"end-{len(text)+2}c linestart")
            tag_id = f"c_{tag}"
            self._log.tag_config(tag_id, foreground=palette[tag])
            self._log.tag_add(tag_id, start, end)
        self._log.see("end")
        self._log.configure(state="disabled")


# ── Helper ────────────────────────────────────────────────────────────────────

def _lbl(parent, text, col, row, span=1, pad_top=4):
    ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(size=10, weight="bold"),
        text_color="#8b949e",
    ).grid(row=row, column=col, columnspan=span,
           padx=(16, 4), pady=(pad_top, 0), sticky="w")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    app = Doc2MdApp()
    app.mainloop()


if __name__ == "__main__":
    main()
