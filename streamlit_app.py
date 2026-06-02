"""
doc2md — Streamlit web app
Convert PDF, DOCX, XLSX, PPTX, HTML, CSV, TXT to Markdown
© Rahul Mehta · All rights reserved
"""

import os
import sys
import tempfile
import zipfile
import io

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from doc2md.detector import detect_type
from doc2md.exceptions import Doc2MdError, UnsupportedFormat
from doc2md.registry import get_converter

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="doc2md — Document to Markdown",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Header */
.hero { text-align: center; padding: 2rem 0 1rem 0; }
.hero h1 { font-size: 2.6rem; font-weight: 800; color: #58a6ff; margin: 0; }
.hero p  { color: #8b949e; font-size: 1.05rem; margin-top: 0.3rem; }

/* Ribbon cards */
.ribbon {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 1rem 1.2rem 0.8rem;
    margin-bottom: 1rem;
}
.ribbon-title {
    font-size: 0.72rem;
    font-weight: 700;
    color: #8b949e;
    letter-spacing: .08em;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}

/* Badges */
.badge-ok   { color: #3fb950; font-weight: 600; }
.badge-fail { color: #f85149; font-weight: 600; }
.badge-skip { color: #e3b341; font-weight: 600; }

/* Footer */
.footer {
    text-align: center;
    color: #484f58;
    font-size: 0.8rem;
    margin-top: 3rem;
    padding-top: 1rem;
    border-top: 1px solid #30363d;
}

/* Hide default streamlit footer */
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Hero header ───────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>📄 doc2md</h1>
  <p>Convert any document to clean Markdown — offline, instant, no cloud.</p>
</div>
""", unsafe_allow_html=True)

# ── Supported formats badge row ───────────────────────────────────────────────
fmt_cols = st.columns(8)
for col, fmt in zip(fmt_cols, ["PDF", "DOCX", "XLSX", "PPTX", "HTML", "CSV", "TXT", "MD"]):
    col.markdown(
        f"<div style='text-align:center;background:#21262d;border-radius:6px;"
        f"padding:4px 0;font-size:0.75rem;font-weight:700;color:#58a6ff;'>{fmt}</div>",
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Sidebar — options ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Options")
    show_preview = st.checkbox("Show Markdown preview", value=True)
    show_raw     = st.checkbox("Show raw Markdown source", value=False)
    st.markdown("---")
    st.markdown("### ℹ️ About")
    st.markdown(
        "**doc2md** converts documents to Markdown locally in your browser session. "
        "No file is ever uploaded to a third-party server."
    )
    st.markdown("---")
    st.markdown(
        "<div style='color:#484f58;font-size:0.78rem;'>"
        "© <b>Rahul Mehta</b><br>All rights reserved</div>",
        unsafe_allow_html=True,
    )

# ── Upload ribbon ─────────────────────────────────────────────────────────────
st.markdown('<div class="ribbon"><div class="ribbon-title">📂 Upload Documents</div>', unsafe_allow_html=True)

uploaded_files = st.file_uploader(
    label="Drop files here or click to browse",
    type=["pdf", "docx", "xlsx", "pptx", "html", "htm", "csv", "txt", "md"],
    accept_multiple_files=True,
    help="You can upload multiple files at once.",
    label_visibility="collapsed",
)

st.markdown('</div>', unsafe_allow_html=True)

# ── Convert ───────────────────────────────────────────────────────────────────
if uploaded_files:
    st.markdown(
        f"<div style='color:#8b949e;font-size:0.88rem;margin-bottom:0.6rem;'>"
        f"<b>{len(uploaded_files)}</b> file(s) ready to convert</div>",
        unsafe_allow_html=True,
    )

    convert_btn = st.button(
        "▶  Convert to Markdown",
        type="primary",
        use_container_width=False,
    )

    if convert_btn:
        results   = []   # (filename, md_text | None, error | None)
        zip_buf   = io.BytesIO()
        converted = 0
        failed    = 0

        progress = st.progress(0, text="Converting…")

        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for i, uf in enumerate(uploaded_files):
                progress.progress(
                    (i + 1) / len(uploaded_files),
                    text=f"Converting {uf.name}…",
                )
                # Write to a temp file so converters can open it by path
                suffix = os.path.splitext(uf.name)[1]
                with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                    tmp.write(uf.read())
                    tmp_path = tmp.name

                try:
                    type_key  = detect_type(tmp_path)
                    converter = get_converter(type_key)
                    md        = converter(tmp_path)
                    results.append((uf.name, md, None))
                    converted += 1
                    # Add to ZIP
                    md_name = os.path.splitext(uf.name)[0] + ".md"
                    zf.writestr(md_name, md)
                except (UnsupportedFormat, Doc2MdError) as exc:
                    results.append((uf.name, None, str(exc)))
                    failed += 1
                finally:
                    os.unlink(tmp_path)

        progress.empty()

        # Summary row
        c1, c2, c3 = st.columns(3)
        c1.metric("✅ Converted", converted)
        c2.metric("❌ Failed",    failed)
        c3.metric("📦 Total",     len(uploaded_files))

        # Download all as ZIP if more than one converted
        if converted > 1:
            zip_buf.seek(0)
            st.download_button(
                label="⬇️  Download all as ZIP",
                data=zip_buf,
                file_name="doc2md_output.zip",
                mime="application/zip",
                use_container_width=False,
            )

        st.markdown("---")

        # Per-file results
        for fname, md, err in results:
            if err:
                st.markdown(
                    f'<span class="badge-fail">[FAIL]</span> **{fname}** — {err}',
                    unsafe_allow_html=True,
                )
                continue

            md_name = os.path.splitext(fname)[0] + ".md"
            st.markdown(
                f'<span class="badge-ok">[OK]</span> **{fname}** → `{md_name}`',
                unsafe_allow_html=True,
            )

            col_dl, col_exp = st.columns([1, 5])
            with col_dl:
                st.download_button(
                    label="⬇️ Download",
                    data=md.encode("utf-8"),
                    file_name=md_name,
                    mime="text/markdown",
                    key=f"dl_{fname}",
                )

            if show_preview or show_raw:
                with st.expander(f"👁 Preview — {fname}", expanded=False):
                    if show_preview:
                        st.markdown("**Rendered preview:**")
                        st.markdown(md[:8000] + ("\n\n*…truncated for preview*" if len(md) > 8000 else ""))
                    if show_raw:
                        st.markdown("**Raw Markdown:**")
                        st.code(md[:8000], language="markdown")

else:
    st.info(
        "Upload one or more files above to get started. "
        "All conversion happens in your session — nothing is stored.",
        icon="💡",
    )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="footer">
  📄 <strong>doc2md</strong> &nbsp;·&nbsp;
  © <strong>Rahul Mehta</strong> &nbsp;·&nbsp;
  All rights of this tool are with Rahul Mehta &nbsp;·&nbsp;
  Built with Streamlit
</div>
""", unsafe_allow_html=True)
