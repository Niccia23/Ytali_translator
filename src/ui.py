import base64
import os
from typing import Optional

import streamlit as st


def _img_to_data_uri(path: Optional[str]) -> Optional[str]:
    """Return a data URI for a local image (png/jpg/webp), or None if missing."""
    if not path or not os.path.exists(path):
        return None

    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")

    ext = os.path.splitext(path)[1].lower().strip(".")
    mime = "png" if ext == "png" else "webp" if ext == "webp" else "jpeg"
    return "data:image/%s;base64,%s" % (mime, b64)


def apply_enterprise_ui(watermark_logo_path: Optional[str] = None, watermark_size_px: int = 190, watermark_opacity: float = 0.10):
    """Apply a minimal enterprise UI and (optionally) a watermark logo bottom-right."""
    watermark_css = ""
    watermark_uri = _img_to_data_uri(watermark_logo_path)

    if watermark_uri:
        # NOTE: body::after + pointer-events:none is the safest watermark pattern
        watermark_css = f"""
        body::after {{
          content: "";
          position: fixed;
          right: 24px;
          bottom: 24px;
          width: {watermark_size_px}px;
          height: {watermark_size_px}px;
          background-image: url("{watermark_uri}");
          background-repeat: no-repeat;
          background-size: contain;
          opacity: {watermark_opacity};
          pointer-events: none;   /* never block clicks */
          z-index: 0;
        }}
        """

    st.markdown(
        f"""
        <style>
        /* Page background */
        .stApp {{
          background-color: #F3F5F7;
        }}

        {watermark_css}

        /* Ensure app content stays above watermark */
        .block-container {{
          position: relative;
          z-index: 1;
          max-width: 1100px;
          padding-top: 1.6rem;
          padding-bottom: 2.5rem;
        }}

        /* Typography */
        html, body, [class*="css"] {{
          font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial;
          color: #0f172a;
        }}

        /* Top header bar */
        .topbar {{
          background: #ffffff;
          border: 1px solid #E5E7EB;
          border-radius: 14px;
          padding: 16px 18px;
          box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 14px;
          margin-bottom: 14px;
        }}
        .topbar h1 {{
          font-size: 1.25rem;
          margin: 0;
          font-weight: 800;
          letter-spacing: -0.01em;
        }}
        .topbar .sub {{
          margin-top: 4px;
          color: #475569;
          font-size: 0.95rem;
          line-height: 1.35;
        }}
        .tag {{
          display: inline-flex;
          align-items: center;
          border: 1px solid #E5E7EB;
          background: #F8FAFC;
          border-radius: 999px;
          padding: 4px 10px;
          font-size: 0.84rem;
          color: #334155;
          white-space: nowrap;
        }}

        /* Cards */
        .card {{
          background: #ffffff;
          border: 1px solid #E5E7EB;
          border-radius: 14px;
          padding: 16px 18px;
          box-shadow: 0 8px 24px rgba(15, 23, 42, 0.05);
          margin-bottom: 12px;
        }}
        .card-title {{
          font-weight: 800;
          margin: 0 0 6px 0;
          font-size: 1.02rem;
        }}
        .muted {{
          color: #475569;
          font-size: 0.95rem;
          line-height: 1.45;
        }}

        /* Make uploader area feel like a clear dropzone */
        [data-testid="stFileUploader"] > div {{
          background: #F8FAFC;
          border: 1px dashed #CBD5E1;
          border-radius: 12px;
          padding: 12px;
        }}

        /* Buttons */
        .stButton>button, .stDownloadButton>button {{
          border-radius: 12px !important;
          padding: 0.65rem 1rem !important;
          font-weight: 800 !important;
        }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{
          background: #FBFBFC;
          border-right: 1px solid #E5E7EB;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_topbar(header_logo_path: Optional[str] = None):
    logo_uri = _img_to_data_uri(header_logo_path)

    # Top bar container
    st.markdown('<div class="topbar">', unsafe_allow_html=True)

    left, right = st.columns([3, 2], gap="small")

    with left:
        cols = st.columns([1, 10], gap="small") if logo_uri else None
        if logo_uri:
            with cols[0]:
                st.image(header_logo_path, width=48)
            with cols[1]:
                st.markdown("## Italian → English Translator")
                st.caption("Upload an Italian .txt and generate: Literal + cultural notes, and Neutral reader-friendly.")
        else:
            st.markdown("## Italian → English Translator")
            st.caption("Upload an Italian .txt and generate: Literal + cultural notes, and Neutral reader-friendly.")

    with right:
        st.markdown(
            """
            <div style="display:flex; gap:10px; flex-wrap:wrap; justify-content:flex-end; padding-top:6px;">
              <span class="tag">Input: .txt</span>
              <span class="tag">Output: 2× .txt</span>
              <span class="tag">A/B Models</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)


