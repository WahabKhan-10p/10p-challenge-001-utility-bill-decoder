"""Streamlit app: upload a bill, see its details, ask questions, generate the CSVs (guide §7.1).

Run from source/:  streamlit run src/bill_decoder/entrypoints/web/app.py
All logic lives in the application use cases; this file only renders and maps errors.
"""

from __future__ import annotations

import csv
import io
import logging
import uuid
from pathlib import Path

import streamlit as st

from bill_decoder.adapters.csv_files import (
    LEVEL1_FILE,
    LEVEL2_FILE,
    bill_images,
    read_rows,
    write_rows,
)
from bill_decoder.adapters.settings import Settings
from bill_decoder.application.answer_question import MAX_QUESTION_CHARS
from bill_decoder.application.csv_validator import validate_submission
from bill_decoder.application.extract_bill import BillReading
from bill_decoder.domain.errors import BillDecoderError
from bill_decoder.domain.image import PreparedImage
from bill_decoder.entrypoints.compose import App, build_app
from bill_decoder.entrypoints.web.presenter import (
    DETAIL_GROUPS,
    SUMMARY_KEYS,
    bill_id_from_filename,
    detail_rows,
    display_value,
    escape_markdown,
    label,
    line_rows,
)

MAX_READS_PER_SESSION = 20
MAX_QUESTIONS_PER_SESSION = 100
MAX_GENERATES_PER_SESSION = 3
MISSING_FOLDERS = (
    "The bills or templates folder wasn't found. Set BILLS_DIR and TEMPLATES_DIR in "
    "source/.env (see README), or use the command line."
)
SUGGESTED_QUESTIONS = (
    "How much fuel adjustment am I being charged, and for which month?",
    "If I don't pay on time, what late payment surcharges will be added?",
    "What are my average monthly units consumed, and how does this month compare?",
    "If I consume the same units as last month, what would my bill be roughly?",
)
_log = logging.getLogger("bill_decoder.web")


@st.cache_resource
def _app() -> App:
    return build_app(Settings())


def _within_limit(counter: str, limit: int) -> bool:
    used = int(st.session_state.get(counter, 0))
    if used >= limit:
        st.warning("You've reached this session's limit. Refresh the page to start over.")
        return False
    st.session_state[counter] = used + 1
    return True


def _show_error(error: BillDecoderError) -> None:
    ref = uuid.uuid4().hex[:8]
    _log.warning("ref=%s %s: %s", ref, type(error).__name__, error)
    st.error(f"{error.user_message} (ref {ref})")


def _sample_folders(settings: Settings) -> dict[str, Path]:
    """Server-side allow-list from settings; the app never accepts a typed path (SEC-02)."""
    folders = {"Test bills": settings.bills_dir, "Training bills": settings.train_bills_dir}
    return {name: path for name, path in folders.items() if path.is_dir()}


def _pick_bill(settings: Settings) -> tuple[bytes, str] | None:
    upload, sample = st.tabs(["Upload a bill", "Use a sample bill"])
    with upload:
        file = st.file_uploader(
            "Bill image (PNG, JPG or WEBP, up to 10 MB)", type=["png", "jpg", "jpeg", "webp"]
        )
        if file is not None:
            return file.getvalue(), bill_id_from_filename(file.name)
    with sample:
        folders = _sample_folders(settings)
        if not folders:
            st.info("No sample bills found next to source/. Upload a bill instead.")
            return None
        folder = st.selectbox("Folder", list(folders))
        images = bill_images(folders[folder]) if folder else {}
        choice = st.selectbox("Bill", ["", *images])
        if choice:
            return images[choice](), choice
    return None


def _prepare(app: App, raw: bytes) -> PreparedImage | None:
    """Validate the upload before showing it: a corrupt file gets our message, not a crash."""
    try:
        return app.extract.prepare(raw)
    except BillDecoderError as error:
        _show_error(error)
        return None


def _read(app: App, raw: bytes, bill_id: str) -> BillReading | None:
    key = f"reading:{hash(raw)}"
    if key in st.session_state:
        cached: BillReading = st.session_state[key]
        return cached
    if not _within_limit("reads", MAX_READS_PER_SESSION):
        return None
    try:
        with st.spinner("Reading the bill… (up to a minute the first time)"):
            reading = app.extract(raw, bill_id)
    except BillDecoderError as error:
        _show_error(error)
        return None
    st.session_state[key] = reading
    return reading


def _render_details(reading: BillReading) -> None:
    data = reading.level1_json
    columns = st.columns(len(SUMMARY_KEYS))
    for column, key in zip(columns, SUMMARY_KEYS, strict=True):
        column.metric(label(key), display_value(key, data.get(key)))
    left, right = st.columns(2)
    for index, (title, keys) in enumerate(DETAIL_GROUPS.items()):
        target = left if index % 2 == 0 else right
        target.markdown(f"**{title}**")
        target.dataframe(detail_rows(data, keys), hide_index=True, width="stretch")
    charges, taxes = st.columns(2)
    charges.markdown("**Charges**")
    charges.dataframe(
        line_rows(data["charges"]) or [{"Type": "None listed", "Amount": ""}],
        hide_index=True,
        width="stretch",
    )
    taxes.markdown("**Taxes**")
    taxes.dataframe(
        line_rows(data["taxes"]) or [{"Type": "Not itemised on bill", "Amount": ""}],
        hide_index=True,
        width="stretch",
    )
    if reading.warnings:
        with st.expander(f"Consistency notes ({len(reading.warnings)})"):
            for warning in reading.warnings:
                st.text(warning)
    with st.expander("Level 1 JSON"):
        st.json(data)


def _render_questions(app: App, reading: BillReading) -> None:
    st.subheader("Ask about this bill")
    cols = st.columns(len(SUGGESTED_QUESTIONS))
    for col, suggestion in zip(cols, SUGGESTED_QUESTIONS, strict=True):
        if col.button(suggestion, width="stretch"):
            st.session_state["question"] = suggestion
    question = st.text_input("Your question", key="question", max_chars=MAX_QUESTION_CHARS)
    if not question.strip() or not _within_limit("questions", MAX_QUESTIONS_PER_SESSION):
        return
    with st.spinner("Working it out…"):
        answer = app.answer.free_form(reading.context, reading.level1_json, question)
    st.info(escape_markdown(answer.text))
    st.caption(f"Answered by: {answer.source} · numbers computed in code from the bill")


def _render_generate(app: App) -> None:
    st.sidebar.header("Generate results")
    st.sidebar.caption(
        "Runs the solution on the test bills and writes output/level1.csv and "
        "output/level2.csv. CLI: python -m bill_decoder generate"
    )
    if not st.sidebar.button("Generate level1.csv and level2.csv"):
        return
    if not _within_limit("generates", MAX_GENERATES_PER_SESSION):
        return
    settings = app.settings
    try:
        with st.spinner("Generating… (cached bills are instant)"):
            level1_t = read_rows(settings.templates_dir / LEVEL1_FILE)
            level2_t = read_rows(settings.templates_dir / LEVEL2_FILE)
            result = app.generate(level1_t, level2_t, bill_images(settings.bills_dir))
            _write_outputs(settings.output_dir, result.level1_rows, result.level2_rows)
    except BillDecoderError as error:
        _show_error(error)
        return
    except OSError as error:  # missing or unreadable bills/templates folder
        _log.warning("generate failed: %s", type(error).__name__)
        st.sidebar.error(MISSING_FOLDERS)
        return
    checks = validate_submission(level1_t, result.level1_rows, level2_t, result.level2_rows)
    for check in checks:
        (st.sidebar.success if check.passed else st.sidebar.error)(check.name)
    if result.failed:
        st.sidebar.warning("Could not read: " + ", ".join(result.failed))
    for name, rows in ((LEVEL1_FILE, result.level1_rows), (LEVEL2_FILE, result.level2_rows)):
        st.sidebar.download_button(f"Download {name}", _to_csv(rows), file_name=name)


def _write_outputs(folder: Path, level1: list[list[str]], level2: list[list[str]]) -> None:
    write_rows(folder / LEVEL1_FILE, level1)
    write_rows(folder / LEVEL2_FILE, level2)


def _to_csv(rows: list[list[str]]) -> str:
    buffer = io.StringIO()
    csv.writer(buffer, lineterminator="\r\n").writerows(rows)
    return buffer.getvalue()


def main() -> None:
    """Render the page."""
    st.set_page_config(page_title="Utility Bill Decoder", layout="wide")
    st.title("Utility Bill Decoder")
    st.caption("K-Electric, LESCO and IESCO bills · details and answers come only from the bill")
    app = _app()
    if not app.online:
        st.warning(
            "API key missing: set GEMINI_API_KEY in source/.env. Bills that were read before "
            "(cached) still work; new bills can't be read."
        )
    _render_generate(app)
    picked = _pick_bill(app.settings)
    if picked is None:
        st.info("Upload a bill image or pick a sample bill to begin.")
        return
    raw, bill_id = picked
    image = _prepare(app, raw)
    if image is None:
        return
    image_col, details_col = st.columns([2, 3])
    image_col.image(image.data, caption="Your bill", width="stretch")  # re-encoded, never raw
    with details_col:
        reading = _read(app, raw, bill_id)
        if reading is None:
            return
        st.subheader("Bill details")
        _render_details(reading)
    _render_questions(app, reading)


main()
