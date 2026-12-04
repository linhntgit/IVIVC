"""Guard report view parity and project round-tripping across sessions."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pytest
import streamlit as st
from docx import Document
from PIL import Image

from components import pdf_report_generator as pdf
from components import report_layout
from components import word_report_generator as word
from components.report_content import capture_report_views, current_report_views, report_dataframe, report_plot
from core.state_manager import export_project_json, import_project_json, init_session_state


def _render_views(monkeypatch):
    monkeypatch.setattr(st, "session_state", {})
    monkeypatch.setattr(st, "dataframe", lambda *args, **kwargs: None)
    monkeypatch.setattr(st, "plotly_chart", lambda *args, **kwargs: None)
    init_session_state()
    frame = pd.DataFrame({"parameter": [1.25, 2.5], "excluded": [999, 999]}, index=["A", "B"])
    with capture_report_views(1):
        report_dataframe("Kết quả", "Bảng thử", frame.style,
                         column_config={"parameter": {"label": "Thông số"}, "excluded": None})
        report_plot("Kết quả", "Hình thử", go.Figure(go.Scatter(x=[0, 1], y=[2, 3])))


def test_report_views_survive_project_restore_and_omit_mismatched_inputs(monkeypatch):
    _render_views(monkeypatch)
    view = current_report_views()[1]
    saved = export_project_json()
    st.session_state.clear()
    import_project_json(saved)
    restored = current_report_views()[1]
    assert restored["revision"] == view["revision"]
    assert restored["items"][0]["data"].columns.tolist() == ["index", "Thông số"]
    assert restored["items"][0]["data"]["Thông số"].tolist() == [1.25, 2.5]
    assert restored["items"][1]["data"] == view["items"][1]["data"]

    st.session_state["iv_dose"] *= 2
    assert 1 not in current_report_views()


def test_word_and_pdf_use_the_same_numbered_tables_figures_and_headings(monkeypatch):
    _render_views(monkeypatch)
    buffer = BytesIO()
    Image.new("RGB", (2250, 1000), color="white").save(buffer, format="PNG")
    captured = []

    def image_export(blocks):
        captured.append([(block.kind, block.title) for block in blocks])
        return {block.title: buffer.getvalue() for block in blocks if block.kind == "figure"}

    monkeypatch.setattr(word, "print_figures", image_export)
    monkeypatch.setattr(pdf, "print_figures", image_export)
    doc = Document(BytesIO(word.generate_word_report_bytes()))
    assert len(doc.inline_shapes) == 1
    assert any(p.style.name == "Heading 2" and "Kết quả" in p.text for p in doc.paragraphs)
    assert any(p.style.name == "Caption" and "Hình thử" in p.text for p in doc.paragraphs)
    assert all(table.rows[0]._tr.xpath("./w:trPr/w:tblHeader") for table in doc.tables)
    payload = pdf.generate_pdf_report_bytes()
    assert payload.startswith(b"%PDF")
    assert b"/Type /Outlines" in payload
    assert captured[0] == captured[1]


def test_print_figures_downloads_chrome_and_retries_when_browser_missing(monkeypatch):
    png_bytes = BytesIO()
    Image.new("RGB", (10, 10), color="white").save(png_bytes, format="PNG")
    expected = png_bytes.getvalue()
    fig = go.Figure(go.Scatter(x=[0, 1], y=[2, 3]))
    blocks = [report_layout.Block("figure", "Hình 1.1. Thử nghiệm", fig.to_json())]

    write_calls = 0
    download_calls = 0

    def fake_write_images(*, fig, file, scale):
        nonlocal write_calls
        write_calls += 1
        if write_calls == 1:
            raise RuntimeError("Kaleido requires Google Chrome to be installed.")
        for path in file:
            Path(path).write_bytes(expected)

    def fake_download():
        nonlocal download_calls
        download_calls += 1

    monkeypatch.setattr(report_layout.pio, "write_images", fake_write_images)
    monkeypatch.setattr(report_layout, "_download_kaleido_chrome", fake_download)

    rendered = report_layout.print_figures(blocks)
    assert rendered == {"Hình 1.1. Thử nghiệm": expected}
    assert download_calls == 1
    assert write_calls == 2


def test_print_figures_surfaces_detail_without_downloading_on_other_errors(monkeypatch):
    fig = go.Figure(go.Scatter(x=[0, 1], y=[2, 3]))
    blocks = [report_layout.Block("figure", "Hình 1.1. Thử nghiệm", fig.to_json())]

    def fake_write_images(*, fig, file, scale):
        raise TimeoutError("render timed out")

    def fake_download():
        raise AssertionError("should not download")

    monkeypatch.setattr(report_layout.pio, "write_images", fake_write_images)
    monkeypatch.setattr(report_layout, "_download_kaleido_chrome", fake_download)

    with pytest.raises(RuntimeError) as exc_info:
        report_layout.print_figures(blocks)

    message = str(exc_info.value)
    assert "Không thể kết xuất đồ thị." in message
    assert "TimeoutError: render timed out" in message


def test_packages_txt_declares_chromium_with_lf_line_endings():
    packages_path = Path(__file__).resolve().parents[1] / "packages.txt"
    raw = packages_path.read_bytes()
    assert b"\r" not in raw
    lines = [line.strip() for line in raw.decode("utf-8").splitlines() if line.strip()]
    assert "chromium" in lines
    assert "fonts-liberation2" in lines
