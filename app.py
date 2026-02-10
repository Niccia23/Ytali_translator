import os
from datetime import datetime

import streamlit as st

from src.ui import apply_enterprise_ui, render_topbar
from src.text_utils import safe_decode, chunk_text
from src.providers import ModelConfig
from src.runner import run_translation_two_models

APP_TITLE = "Italian → English Translator (A/B)"

# Safe defaults.
# IMPORTANT: Gemini model ids vary by account — use the "List Gemini models" button to pick a valid one.
DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"
DEFAULT_GEMINI_MODEL = "gemini-3-flash-preview"  # common default; may differ for your key


def _get_secrets_safe() -> dict:
    try:
        return dict(st.secrets)
    except Exception:
        return {}


def _default_key_for(provider_label: str, secrets: dict) -> str:
    return secrets.get("OPENAI_API_KEY", "") if provider_label == "OpenAI" else secrets.get("GEMINI_API_KEY", "")


def _default_model_for(provider_label: str) -> str:
    return DEFAULT_OPENAI_MODEL if provider_label == "OpenAI" else DEFAULT_GEMINI_MODEL


def _list_gemini_models(api_key: str):
    """Lists Gemini models available for this API key (via OpenAI-compat endpoint)."""
    from openai import OpenAI

    if not api_key:
        st.error("Missing Gemini API key. Set it in the sidebar first.")
        return

    client = OpenAI(
        api_key=api_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )

    try:
        models = client.models.list()
        ids = []
        for m in models:
            mid = getattr(m, "id", None)
            if mid:
                ids.append(mid)
        ids = sorted(set(ids))
        if not ids:
            st.warning("No models returned. Double-check your Gemini API key and access.")
            return
        st.session_state["gemini_models_cache"] = ids
        st.success(f"Found {len(ids)} Gemini models for your key.")
    except Exception as e:
        st.error(f"Could not list Gemini models: {e}")


def sidebar_settings():
    st.subheader("Settings")
    secrets = _get_secrets_safe()

    # ---- Branding
    st.markdown("### Branding")
    header_logo_path = st.text_input(
        "Header logo path (top-left)",
        value=st.session_state.get("header_logo_path", "assets/logo.webp"),
        key="header_logo_path",
        help="Logo shown in the top bar. Use a clean logo (png/webp/jpg).",
    )
    watermark_logo_path = st.text_input(
        "Watermark logo path (bottom-right)",
        value=st.session_state.get("watermark_logo_path", "assets/logo.webp"),
        key="watermark_logo_path",
        help="Watermark shown bottom-right. Can be same as header logo or different.",
    )

    with st.expander("Watermark styling", expanded=False):
        watermark_size_px = st.slider(
            "Watermark size (px)", 80, 320, int(st.session_state.get("watermark_size_px", 190)), 10
        )
        watermark_opacity = st.slider(
            "Watermark opacity", 0.02, 0.25, float(st.session_state.get("watermark_opacity", 0.10)), 0.01
        )

    st.divider()

    # ---- Model A
    st.markdown("### Model A")

    if "prov_a" not in st.session_state:
        st.session_state["prov_a"] = "OpenAI"
    if "model_a" not in st.session_state:
        st.session_state["model_a"] = _default_model_for(st.session_state["prov_a"])
    if "key_a" not in st.session_state:
        st.session_state["key_a"] = _default_key_for(st.session_state["prov_a"], secrets)

    def _on_provider_a_change():
        prov = st.session_state["prov_a"]
        st.session_state["model_a"] = _default_model_for(prov)
        st.session_state["key_a"] = _default_key_for(prov, secrets)

    provider_a = st.selectbox(
        "Provider A",
        ["OpenAI", "Gemini"],
        key="prov_a",
        on_change=_on_provider_a_change,
    )
    key_a = st.text_input("API key A", key="key_a", type="password")

    # If Gemini selected, help user choose a valid model
    if provider_a == "Gemini":
        colx, coly = st.columns([1, 1])
        with colx:
            if st.button("List Gemini models (for this key)", use_container_width=True):
                _list_gemini_models(st.session_state.get("key_a", "").strip())
        with coly:
            cached = st.session_state.get("gemini_models_cache", [])
            if cached:
                st.caption("Pick a valid Gemini model:")
                st.session_state["model_a"] = st.selectbox("Gemini model A", cached, key="model_a_picker")
    model_a = st.text_input("Model A", key="model_a")

    st.divider()

    # ---- Model B
    st.markdown("### Model B")

    if "prov_b" not in st.session_state:
        st.session_state["prov_b"] = "OpenAI"
    if "model_b" not in st.session_state:
        st.session_state["model_b"] = _default_model_for(st.session_state["prov_b"])
    if "key_b" not in st.session_state:
        st.session_state["key_b"] = _default_key_for(st.session_state["prov_b"], secrets)

    def _on_provider_b_change():
        prov = st.session_state["prov_b"]
        st.session_state["model_b"] = _default_model_for(prov)
        st.session_state["key_b"] = _default_key_for(prov, secrets)

    provider_b = st.selectbox(
        "Provider B",
        ["OpenAI", "Gemini"],
        key="prov_b",
        on_change=_on_provider_b_change,
    )
    key_b = st.text_input("API key B", key="key_b", type="password")

    if provider_b == "Gemini":
        colx, coly = st.columns([1, 1])
        with colx:
            if st.button("List Gemini models (for this key) ", use_container_width=True):
                _list_gemini_models(st.session_state.get("key_b", "").strip())
        with coly:
            cached = st.session_state.get("gemini_models_cache", [])
            if cached:
                st.caption("Pick a valid Gemini model:")
                st.session_state["model_b"] = st.selectbox("Gemini model B", cached, key="model_b_picker")
    model_b = st.text_input("Model B", key="model_b")

    st.divider()

    # ---- Advanced
    with st.expander("Advanced", expanded=False):
        chunk_chars = st.slider(
            "Chunk size (characters)", 3000, 15000, int(st.session_state.get("chunk_chars", 9000)), 500
        )
        compare_first_n_chunks = st.number_input(
            "Compare only first N chunks (optional)",
            min_value=0,
            max_value=200,
            value=int(st.session_state.get("compare_first_n_chunks", 0)),
            help="Set >0 to reduce cost and compare only the first chunks.",
        )
        save_local = st.toggle("Also save to outputs/ folder", value=bool(st.session_state.get("save_local", True)))
        preview = st.toggle("Show Italian preview", value=bool(st.session_state.get("preview", False)))
        debug = st.toggle("Show debug info", value=bool(st.session_state.get("debug", False)))

    st.caption("Tip: chunk size ~9000 works well for most articles.")

    return {
        "header_logo_path": (header_logo_path or "").strip() or None,
        "watermark_logo_path": (watermark_logo_path or "").strip() or None,
        "watermark_size_px": int(watermark_size_px),
        "watermark_opacity": float(watermark_opacity),
        "provider_a": provider_a,
        "model_a": (model_a or "").strip(),
        "key_a": (key_a or "").strip(),
        "provider_b": provider_b,
        "model_b": (model_b or "").strip(),
        "key_b": (key_b or "").strip(),
        "chunk_chars": int(chunk_chars),
        "compare_first_n_chunks": int(compare_first_n_chunks) if int(compare_first_n_chunks) > 0 else None,
        "save_local": bool(save_local),
        "preview": bool(preview),
        "debug": bool(debug),
    }


def make_cfg(provider_label: str, model: str, api_key: str, ab_label: str) -> ModelConfig:
    provider = "openai" if provider_label == "OpenAI" else "gemini"
    return ModelConfig(
        provider=provider,
        model=model,
        api_key=api_key,
        label=f"{ab_label}: {provider_label} / {model}",
    )


def main():
    st.set_page_config(page_title=APP_TITLE, page_icon="📰", layout="wide")

    with st.sidebar:
        cfg = sidebar_settings()

    # UI styling + header
    apply_enterprise_ui(
        watermark_logo_path=cfg["watermark_logo_path"],
        watermark_size_px=cfg["watermark_size_px"],
        watermark_opacity=cfg["watermark_opacity"],
    )
    render_topbar(cfg["header_logo_path"])

    # --- Run-time config badge (place RIGHT HERE, after topbar)
    st.markdown(
        f"""
        <div style="display:flex; gap:10px; flex-wrap:wrap; margin: 8px 0 14px 0;">
          <span style="font-size:12px; padding:6px 10px; border-radius:999px;
            border:1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.04);">
            <b>Run-time config</b>
          </span>

          <span style="font-size:12px; padding:6px 10px; border-radius:999px;
            border:1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.04);">
            A: {cfg["provider_a"]} / {cfg["model_a"]}
          </span>

          <span style="font-size:12px; padding:6px 10px; border-radius:999px;
            border:1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.04);">
            B: {cfg["provider_b"]} / {cfg["model_b"]}
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- STEP 1
    st.markdown(
        """
        <div class="card">
          <div class="card-title">Step 1 — Upload and generate</div>
          <div class="muted">Upload a <b>.txt</b> file in Italian, then click <b>Generate outputs</b>.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("upload_and_generate", clear_on_submit=False):
        uploaded = st.file_uploader(
            "Upload Italian article (.txt)",
            type=["txt"],
            help="Drag & drop a .txt file here, or click Browse files.",
        )

        cta_col1, cta_col2 = st.columns([1, 2])
        with cta_col1:
            submitted = st.form_submit_button("Generate outputs", type="primary", use_container_width=True)
        with cta_col2:
            st.markdown(
                '<div class="muted" style="padding-top:8px;">Outputs: (A) literal + cultural notes, (B) neutral reader-friendly.</div>',
                unsafe_allow_html=True,
            )

    if not submitted:
        st.stop()

    if not uploaded:
        st.error("Please upload a .txt file first.")
        st.stop()

    it_text = safe_decode(uploaded.read()).strip()
    if not it_text:
        st.error("The uploaded file is empty.")
        st.stop()

    if cfg["preview"]:
        st.markdown(
            """
            <div class="card">
              <div class="card-title">Input preview (Italian)</div>
              <div class="muted">Optional preview of the uploaded text.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.text_area("Italian text preview", it_text, height=220)

    chunks = chunk_text(it_text, max_chars=cfg["chunk_chars"])
    if not chunks:
        st.error("Could not parse the input text.")
        st.stop()

    if cfg["debug"]:
        st.markdown("#### Debug")
        st.write("cfg provider_a:", cfg["provider_a"], "model_a:", cfg["model_a"])
        st.write("cfg provider_b:", cfg["provider_b"], "model_b:", cfg["model_b"])
        st.write("session prov_a:", st.session_state.get("prov_a"), "model_a:", st.session_state.get("model_a"))
        st.write("session prov_b:", st.session_state.get("prov_b"), "model_b:", st.session_state.get("model_b"))

    # Model configs
    cfg_a = make_cfg(cfg["provider_a"], cfg["model_a"], cfg["key_a"], "A")
    cfg_b = make_cfg(cfg["provider_b"], cfg["model_b"], cfg["key_b"], "B")

    try:
        cfg_a.validate()
        cfg_b.validate()
    except Exception as e:
        st.error(f"Config error: {e}")
        st.stop()

    # ---- STEP 2
    st.markdown(
        """
        <div class="card">
          <div class="card-title">Step 2 — Processing</div>
          <div class="muted">Translating in chunks for reliability. Please wait until progress completes.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    progress = st.progress(0, text="Starting…")
    results = run_translation_two_models(
        cfg_a,
        cfg_b,
        chunks,
        progress,
        compare_first_n_chunks=cfg["compare_first_n_chunks"],
    )

    st.success("Done. Outputs are ready.")

    # Filenames
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = os.path.splitext(uploaded.name)[0]

    def mk_name(suffix: str) -> str:
        return f"{base_name}_{suffix}_{ts}.txt"

    # Save locally (optional)
    if cfg["save_local"]:
        os.makedirs("outputs", exist_ok=True)
        for label, out in results.items():
            safe_label = label.replace(" / ", "_").replace(":", "").replace(" ", "_").replace("/", "_")
            with open(os.path.join("outputs", mk_name(f"{safe_label}_literal")), "w", encoding="utf-8") as f:
                f.write(out["literal"])
            with open(os.path.join("outputs", mk_name(f"{safe_label}_neutral")), "w", encoding="utf-8") as f:
                f.write(out["neutral"])

    # ---- STEP 3
    st.markdown(
        """
        <div class="card">
          <div class="card-title">Step 3 — Review and download</div>
          <div class="muted">Review both models side-by-side and download outputs as separate <b>.txt</b> files.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_review, tab_download = st.tabs(["Review", "Download files"])

    labels = list(results.keys())
    if len(labels) < 2:
        st.error("Unexpected runner output: expected results for 2 models.")
        st.stop()

    a_label, b_label = labels[0], labels[1]

    with tab_review:
        st.markdown("### Literal + cultural notes (A vs B)")
        col1, col2 = st.columns(2)
        with col1:
            st.subheader(a_label)
            st.text_area("A literal", results[a_label]["literal"], height=420, label_visibility="collapsed")
        with col2:
            st.subheader(b_label)
            st.text_area("B literal", results[b_label]["literal"], height=420, label_visibility="collapsed")

        st.markdown("### Neutral reader-friendly (A vs B)")
        col3, col4 = st.columns(2)
        with col3:
            st.subheader(a_label)
            st.text_area("A neutral", results[a_label]["neutral"], height=420, label_visibility="collapsed")
        with col4:
            st.subheader(b_label)
            st.text_area("B neutral", results[b_label]["neutral"], height=420, label_visibility="collapsed")

    with tab_download:
        st.markdown(f"### {a_label}")
        a1, a2 = st.columns(2)
        with a1:
            st.download_button(
                "Download A — literal (.txt)",
                data=results[a_label]["literal"].encode("utf-8"),
                file_name=mk_name("A_literal"),
                mime="text/plain",
                use_container_width=True,
            )
        with a2:
            st.download_button(
                "Download A — neutral (.txt)",
                data=results[a_label]["neutral"].encode("utf-8"),
                file_name=mk_name("A_neutral"),
                mime="text/plain",
                use_container_width=True,
            )

        st.markdown(f"### {b_label}")
        b1, b2 = st.columns(2)
        with b1:
            st.download_button(
                "Download B — literal (.txt)",
                data=results[b_label]["literal"].encode("utf-8"),
                file_name=mk_name("B_literal"),
                mime="text/plain",
                use_container_width=True,
            )
        with b2:
            st.download_button(
                "Download B — neutral (.txt)",
                data=results[b_label]["neutral"].encode("utf-8"),
                file_name=mk_name("B_neutral"),
                mime="text/plain",
                use_container_width=True,
            )

    st.caption("© Translator prototype — A/B comparison")


if __name__ == "__main__":
    main()
