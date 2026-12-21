"""Streamlit Dashboard for FactChecking (text & image OCR claim verification)."""

from __future__ import annotations

import csv
import io
import tempfile
from pathlib import Path

import streamlit as st

from image_to_text import get_ocr_capabilities, image_to_text
from prompt import (
    DEFAULT_MODEL,
    SAMPLE_CLAIMS,
    fact_check_detailed,
    get_factcheck_capabilities,
)


def _render_result(result) -> None:
    col1, col2, col3 = st.columns(3)
    col1.metric("Verdict", result.verdict)
    col2.metric("Confidence", f"{result.confidence:.0%}")
    col3.metric("Provider", result.provider)

    if result.verdict == "Likely Accurate":
        st.success(result.explanation)
    elif result.verdict == "Likely Misleading":
        st.error(result.explanation)
    else:
        st.warning(result.explanation)

    if result.signals:
        st.markdown("**Detected Signals**")
        for sig in result.signals:
            st.write(f"- {sig}")


def _history_csv(history: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["claim", "verdict", "confidence", "provider", "explanation"])
    writer.writeheader()
    for item in history:
        writer.writerow({k: item.get(k, "") for k in writer.fieldnames})
    return buf.getvalue()


def main() -> None:
    st.set_page_config(
        page_title="FactChecking Assistant",
        page_icon="🔍",
        layout="wide",
    )

    if "history" not in st.session_state:
        st.session_state.history = []

    st.title("FactChecking Assistant")
    st.caption(
        "Verify text claims or screenshot text using OpenAI Chat Completions with automatic offline heuristic fallback."
    )

    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input("OpenAI API Key (optional)", type="password", placeholder="sk-...")
        model = st.text_input("OpenAI Model", value=DEFAULT_MODEL)
        st.divider()
        fc_caps = get_factcheck_capabilities(api_key=api_key or None)
        ocr_caps = get_ocr_capabilities()
        st.subheader("Runtime Status")
        st.write(f"- OpenAI Live Mode: {'✅' if fc_caps['live_openai_ready'] else '⚠️ Offline Heuristic'}")
        st.write(f"- EasyOCR: {'✅' if ocr_caps['easyocr_available'] else '⚠️ Not installed'}")

    tab_text, tab_image, tab_history = st.tabs(
        ["Verify Text Claim", "Verify from Image (OCR)", "History"]
    )

    with tab_text:
        selected_sample = st.selectbox("Load a sample claim (optional)", ["Custom input...", *SAMPLE_CLAIMS])
        default_text = "" if selected_sample == "Custom input..." else selected_sample
        claim_text = st.text_area("Enter a claim to fact-check", value=default_text, height=110)

        if st.button("Check Claim", type="primary"):
            try:
                result = fact_check_detailed(
                    claim_text,
                    api_key=api_key or None,
                    model=model,
                )
                _render_result(result)
                st.session_state.history.insert(0, result.to_dict())
            except Exception as exc:
                st.error(str(exc))

    with tab_image:
        uploaded = st.file_uploader("Upload an image containing text", type=["png", "jpg", "jpeg"])
        if uploaded is not None:
            st.image(uploaded, caption="Uploaded image", width=420)
            if not ocr_caps["easyocr_available"]:
                st.info(
                    "EasyOCR is not installed in this environment. Install with `pip install -e \".[ocr]\"` "
                    "or paste the text into the **Verify Text Claim** tab."
                )
            elif st.button("Extract & Check Image Text"):
                suffix = Path(uploaded.name).suffix or ".png"
                with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
                    tmp.write(uploaded.getvalue())
                    tmp.flush()
                    try:
                        extracted = image_to_text(tmp.name)
                        st.markdown("**Extracted Text**")
                        st.code(extracted or "(no text detected)")
                        if extracted:
                            result = fact_check_detailed(extracted, api_key=api_key or None, model=model)
                            _render_result(result)
                            st.session_state.history.insert(0, result.to_dict())
                    except Exception as exc:
                        st.error(str(exc))

    with tab_history:
        history = st.session_state.history
        if not history:
            st.info("No claims checked yet in this session.")
        else:
            st.dataframe(
                [
                    {
                        "Claim": h["claim"],
                        "Verdict": h["verdict"],
                        "Confidence": f"{h['confidence']:.0%}",
                        "Provider": h["provider"],
                    }
                    for h in history
                ],
                use_container_width=True,
                hide_index=True,
            )
            st.download_button(
                "Export History CSV",
                data=_history_csv(history),
                file_name="factcheck_history.csv",
                mime="text/csv",
            )


if __name__ == "__main__":
    main()
