"""Guard report view parity and project round-tripping across sessions."""

from io import BytesIO

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from docx import Document
from PIL import Image

from components import pdf_report_generator as pdf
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
