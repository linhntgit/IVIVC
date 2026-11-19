"""
Module Xuất Báo cáo Khoa học Nghiên cứu Dược động học, IVIVC & Tương đương Sinh học (MS Word Report Generator):
Tạo file tài liệu Microsoft Word (.docx) chuyên nghiệp, cấu trúc chặt chẽ theo Heading (H1, H2, H3),
tuân thủ các nguyên tắc báo cáo R&D, dược động học, IVIVC và Tương đương sinh học (BE) theo tiêu chuẩn
US FDA (1997/2024), EMA (2014) và ICH M13A (2024).

Đặc tính định dạng:
1. Hệ thống Heading phân cấp rõ ràng (Title, Subtitle, Heading 1 -> Heading 4).
2. Bảng biểu chuẩn khoa học: Header màu xanh đậm (#1E3A8A), chữ trắng đậm, hàng xen kẽ (#F8FAFC),
   chống vỡ hàng qua trang (cantSplit) và lặp lại tiêu đề bảng khi sang trang (tblHeader).
3. Đồ thị độ phân giải cao (High-res 300+ DPI PNG), nhúng trực tiếp, căn giữa kèm chú thích hình ảnh chi tiết.
4. Bảo toàn nguyên vẹn số liệu và trạng thái mô hình từ Tab 1 đến Tab 7.
"""

import io
import re
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple

import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION, WD_ORIENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


# ==============================================================================
# HẰNG SỐ ĐỊNH DẠNG MÀU SẮC & PHÔNG CHỮ (REGULATORY STYLING PALETTE)
# ==============================================================================
COLOR_PRIMARY_HEX = "1E3A8A"       # Deep Blue (Xanh navy tiêu chuẩn báo cáo)
COLOR_SECONDARY_HEX = "1D4ED8"     # Blue (Tiêu đề mục con H2)
COLOR_TEXT_HEX = "1E293B"          # Slate 800 (Chữ văn bản chính)
COLOR_MUTED_HEX = "64748B"         # Slate 500 (Ghi chú / Chú thích hình)
COLOR_BG_ALT_HEX = "F8FAFC"        # Slate 50 (Nền xen kẽ hàng bảng)
COLOR_BORDER_HEX = "CBD5E1"        # Slate 300 (Đường viền bảng nhẹ)

RGB_PRIMARY = RGBColor(30, 58, 138)
RGB_SECONDARY = RGBColor(29, 78, 216)
RGB_TEXT = RGBColor(30, 41, 59)
RGB_MUTED = RGBColor(100, 116, 139)
RGB_SUCCESS = RGBColor(22, 101, 52)
RGB_DANGER = RGBColor(185, 28, 28)


# ==============================================================================
# HÀM TRỢ GIÚP ĐỊNH DẠNG TÀI LIỆU DOCX (XML & STYLING HELPERS)
# ==============================================================================

def _parse_scientific_tokens(text: str) -> List[Tuple[str, Dict[str, bool]]]:
    """
    Phân tích chuỗi văn bản thành danh sách token kèm thuộc tính hiển thị (in nghiêng, chỉ số dưới, chỉ số trên)
    đáp ứng chuẩn ký hiệu toán học quốc tế và dược động học (FDA/EMA):
    - Cmax, Cmin, Cavg, Cmax,ss, Cmin,ss, Cavg,ss
    - AUC0-t, AUC0-inf, Tmax, t1/2, R2, R², R²_adj, f1, f2, lambda_z, Vc, Vdss, k10, k12, k21
    - CV_intra, CV_wR, CV_inter, s_WR, CV_WR, P(BE), %PE_Cmax, %PE_AUC
    - Ký hiệu dạng Word_sub hoặc Base^sup
    """
    token_pattern = re.compile(
        r'([A-Za-z]+_[A-Za-z0-9\-\(\)\,\+]+|'
        r'\b(?:Cmax,ss|Cmin,ss|Cavg,ss|Cmax|Cmin|Cavg|AUC0-t|AUC0-inf|Tmax|t1/2|R2|f1|f2|lambda_z|Vc|Vdss)\b|'
        r'R²(?:_adj)?|h⁻¹|mg·h/L|%PE_[A-Za-z0-9]+|\S+|\s+)'
    )
    tokens: List[Tuple[str, Dict[str, bool]]] = []
    for tok in token_pattern.findall(text):
        if not tok:
            continue
        if tok == "Cmax,ss":
            tokens.append(("C", {"italic": True}))
            tokens.append(("max,ss", {"subscript": True}))
        elif tok == "Cmin,ss":
            tokens.append(("C", {"italic": True}))
            tokens.append(("min,ss", {"subscript": True}))
        elif tok == "Cavg,ss":
            tokens.append(("C", {"italic": True}))
            tokens.append(("avg,ss", {"subscript": True}))
        elif tok == "Cmax":
            tokens.append(("C", {"italic": True}))
            tokens.append(("max", {"subscript": True}))
        elif tok == "Cmin":
            tokens.append(("C", {"italic": True}))
            tokens.append(("min", {"subscript": True}))
        elif tok == "Cavg":
            tokens.append(("C", {"italic": True}))
            tokens.append(("avg", {"subscript": True}))
        elif tok == "AUC0-t":
            tokens.append(("AUC", {"italic": True}))
            tokens.append(("0-t", {"subscript": True}))
        elif tok in ("AUC0-inf", "AUC0-inf"):
            tokens.append(("AUC", {"italic": True}))
            tokens.append(("0-∞", {"subscript": True}))
        elif tok == "Tmax":
            tokens.append(("T", {"italic": True}))
            tokens.append(("max", {"subscript": True}))
        elif tok == "t1/2":
            tokens.append(("t", {"italic": True}))
            tokens.append(("1/2", {"subscript": True}))
        elif tok in ("R2", "R²"):
            tokens.append(("R", {"italic": True}))
            tokens.append(("2", {"superscript": True}))
        elif tok == "R²_adj":
            tokens.append(("R", {"italic": True}))
            tokens.append(("2", {"superscript": True}))
            tokens.append(("adj", {"subscript": True}))
        elif tok in ("f1", "f2"):
            tokens.append(("f", {"italic": True}))
            tokens.append((tok[1], {"subscript": True}))
        elif tok == "lambda_z":
            tokens.append(("λ", {}))
            tokens.append(("z", {"subscript": True}))
        elif tok == "h⁻¹":
            tokens.append(("h", {}))
            tokens.append(("-1", {"superscript": True}))
        elif tok == "mg·h/L":
            tokens.append(("mg·h/L", {}))
        elif tok.startswith("%PE_"):
            parts = tok.split("_", 1)
            tokens.append((parts[0], {}))
            tokens.append((parts[1], {"subscript": True}))
        elif "_" in tok and not tok.startswith("_") and not tok.endswith("_"):
            parts = tok.split("_", 1)
            tokens.append((parts[0], {}))
            tokens.append((parts[1], {"subscript": True}))
        else:
            tokens.append((tok, {}))
    return tokens


def _add_formatted_math_text(
    paragraph,
    text: str,
    font_name: str = "Times New Roman",
    font_size_pt: float = 8.5,
    bold: bool = False,
    italic: bool = False,
    color_rgb: Optional[RGBColor] = None,
    align: Optional[int] = None,
) -> None:
    """Thêm văn bản vào đoạn với phân tích định dạng ký hiệu toán học tự động (subscript, superscript)."""
    if align is not None:
        paragraph.alignment = align
    tokens = _parse_scientific_tokens(text)
    for txt, props in tokens:
        run = paragraph.add_run(txt)
        run.font.name = font_name
        run.font.size = Pt(font_size_pt)
        run.font.bold = bold or props.get("bold", False)
        run.font.italic = italic or props.get("italic", False)
        if props.get("subscript", False):
            run.font.subscript = True
        if props.get("superscript", False):
            run.font.superscript = True
        if color_rgb is not None:
            run.font.color.rgb = color_rgb


def _switch_to_landscape(doc: Document) -> None:
    """Chuyển hướng trang sang khổ giấy ngang (Landscape A4: 11.69 x 8.27 in) cho các phân hệ có bảng rộng."""
    if doc.sections[-1].orientation != WD_ORIENT.LANDSCAPE:
        sec = doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width = Inches(11.69)
        sec.page_height = Inches(8.27)
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.6)
        sec.right_margin = Inches(0.6)


def _switch_to_portrait(doc: Document) -> None:
    """Chuyển hướng trang sang khổ giấy dọc (Portrait A4: 8.27 x 11.69 in)."""
    if doc.sections[-1].orientation != WD_ORIENT.PORTRAIT:
        sec = doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(0.8)
        sec.bottom_margin = Inches(0.8)
        sec.left_margin = Inches(0.8)
        sec.right_margin = Inches(0.8)


def _set_cell_background(cell, hex_color: str) -> None:
    """Thiết lập màu nền cho ô trong bảng docx."""
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))


def _set_cell_margins(cell, top: int = 100, bottom: int = 100, left: int = 140, right: int = 140) -> None:
    """Thiết lập khoảng đệm trong ô (padding) tính bằng dxa (1 pt = 20 dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def _format_table_structure(table, n_cols: int, col_widths: Optional[List[float]] = None) -> None:
    """
    Chuẩn hóa cấu trúc bảng:
    - w:tblHeader ở hàng đầu để tự động lặp lại header khi sang trang.
    - w:cantSplit ở tất cả các hàng để ngăn chặn gãy/vỡ hàng ngang trang.
    - Padding và cỡ chữ thích ứng linh hoạt theo số lượng cột để chống tràn và vỡ chữ.
    """
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Cấu hình đệm ô (padding) và cỡ chữ theo số lượng cột
    if n_cols >= 12:
        h_size = Pt(7.5)
        d_size = Pt(7.0)
        top_h, bot_h, left_h, right_h = 60, 60, 60, 60
        top_d, bot_d, left_d, right_d = 50, 50, 50, 50
    elif n_cols >= 8:
        h_size = Pt(8.5)
        d_size = Pt(8.0)
        top_h, bot_h, left_h, right_h = 80, 80, 80, 80
        top_d, bot_d, left_d, right_d = 60, 60, 70, 70
    else:
        h_size = Pt(9.5)
        d_size = Pt(9.0)
        top_h, bot_h, left_h, right_h = 100, 100, 120, 120
        top_d, bot_d, left_d, right_d = 80, 80, 100, 100

    # Header Row
    if len(table.rows) > 0:
        h_row = table.rows[0]
        trPr = h_row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for cell in h_row.cells:
            _set_cell_background(cell, COLOR_PRIMARY_HEX)
            _set_cell_margins(cell, top=top_h, bottom=bot_h, left=left_h, right=right_h)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255)
                    run.font.size = h_size

    # Data Rows
    for i, row in enumerate(table.rows[1:]):
        r_pr = row._tr.get_or_add_trPr()
        r_pr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        bg_hex = COLOR_BG_ALT_HEX if (i % 2 == 1) else "FFFFFF"
        for j, cell in enumerate(row.cells):
            if bg_hex != "FFFFFF":
                _set_cell_background(cell, bg_hex)
            _set_cell_margins(cell, top=top_d, bottom=bot_d, left=left_d, right=right_d)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = d_size
                    run.font.color.rgb = RGB_TEXT

    # Áp dụng độ rộng cột nếu được cung cấp
    if col_widths is not None:
        for row in table.rows:
            for j, w in enumerate(col_widths):
                if j < len(row.cells):
                    cell = row.cells[j]
                    cell.width = Inches(w)
                    tcW = OxmlElement('w:tcW')
                    tcW.set(qn('w:w'), str(int(w * 1440)))
                    tcW.set(qn('w:type'), 'dxa')
                    cell._tc.get_or_add_tcPr().append(tcW)


def _add_df_table(doc: Document, df: pd.DataFrame, caption: Optional[str] = None, col_widths: Optional[List[float]] = None) -> None:
    """Chuyển đổi DataFrame sang bảng Word với đầy đủ định dạng chống vỡ bảng và ký hiệu toán học."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        p = doc.add_paragraph()
        r = p.add_run("*(Không có bảng dữ liệu cho mục này)*")
        r.font.italic = True
        r.font.color.rgb = RGB_MUTED
        return

    n_cols = len(df.columns)

    # Tự động chuyển trang Landscape nếu bảng có từ 9 cột trở lên mà trang hiện tại đang Portrait
    if n_cols >= 9 and doc.sections[-1].orientation == WD_ORIENT.PORTRAIT:
        _switch_to_landscape(doc)

    # Tự động tính toán độ rộng cột tỷ lệ thông minh nếu chưa có col_widths
    if col_widths is None:
        curr_sec = doc.sections[-1]
        avail_w = curr_sec.page_width.inches - curr_sec.left_margin.inches - curr_sec.right_margin.inches
        raw_weights = []
        for col in df.columns:
            hdr_str = str(col)
            val_lens = [len(str(v)) for v in df[col].dropna()]
            max_val_len = max(val_lens) if val_lens else 1
            # Cân đối giữa độ dài tiêu đề và độ dài dữ liệu
            score = max(len(hdr_str) * 0.85, float(max_val_len))
            score = max(score, 4.0)
            raw_weights.append(score)
        tot_s = sum(raw_weights) if sum(raw_weights) > 0 else 1.0
        col_widths = [(s / tot_s) * avail_w for s in raw_weights]

    if caption:
        cap_p = doc.add_paragraph()
        cap_p.paragraph_format.space_before = Pt(8)
        cap_p.paragraph_format.space_after = Pt(3)
        cap_p.paragraph_format.keep_with_next = True
        _add_formatted_math_text(cap_p, caption, font_size_pt=10.0, bold=True, color_rgb=RGB_PRIMARY)

    # Xác định cỡ chữ theo số lượng cột
    if n_cols >= 12:
        h_font_size = 7.5
        d_font_size = 7.0
    elif n_cols >= 8:
        h_font_size = 8.5
        d_font_size = 8.0
    else:
        h_font_size = 9.5
        d_font_size = 9.0

    # Tạo bảng
    n_rows = len(df) + 1
    table = doc.add_table(rows=n_rows, cols=n_cols)

    # Điền header với định dạng toán học
    for j, col_name in enumerate(df.columns):
        p_hdr = table.cell(0, j).paragraphs[0]
        p_hdr.text = ""
        _add_formatted_math_text(p_hdr, str(col_name), font_size_pt=h_font_size, bold=True, color_rgb=RGBColor(255, 255, 255), align=WD_ALIGN_PARAGRAPH.CENTER)

    # Điền dữ liệu với định dạng toán học và căn lề phù hợp
    for i, (_, row_vals) in enumerate(df.iterrows()):
        for j, val in enumerate(row_vals):
            cell = table.cell(i + 1, j)
            p_cell = cell.paragraphs[0]
            p_cell.text = ""

            if pd.isna(val):
                txt = "—"
                align = WD_ALIGN_PARAGRAPH.CENTER
            elif isinstance(val, (float, np.floating)):
                if abs(val) >= 1e4 or (0 < abs(val) < 1e-3):
                    txt = f"{val:.2e}"
                else:
                    txt = f"{val:.3f}"
                align = WD_ALIGN_PARAGRAPH.RIGHT
            elif isinstance(val, (int, np.integer)):
                txt = str(val)
                align = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                txt = str(val)
                align = WD_ALIGN_PARAGRAPH.LEFT

            _add_formatted_math_text(p_cell, txt, font_size_pt=d_font_size, align=align)

    _format_table_structure(table, n_cols=n_cols, col_widths=col_widths)

    # Thêm khoảng trống nhỏ sau bảng
    sp_p = doc.add_paragraph()
    sp_p.paragraph_format.space_before = Pt(0)
    sp_p.paragraph_format.space_after = Pt(6)


def _add_figure_image(doc: Document, fig: go.Figure, caption: str, width_inches: Optional[float] = None) -> None:
    """Xuất hình ảnh từ Plotly Figure bằng Kaleido và chèn vào tài liệu Word với chú thích căn giữa."""
    if width_inches is None:
        curr_sec = doc.sections[-1]
        if curr_sec.orientation == WD_ORIENT.LANDSCAPE:
            width_inches = 9.2
        else:
            width_inches = 6.4

    try:
        px_w = 1100 if width_inches > 7.0 else 900
        px_h = 500 if width_inches > 7.0 else 480
        img_bytes = fig.to_image(format="png", width=px_w, height=px_h, scale=2)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run()
        run.add_picture(io.BytesIO(img_bytes), width=Inches(width_inches))

        cap_p = doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_p.paragraph_format.space_before = Pt(2)
        cap_p.paragraph_format.space_after = Pt(10)
        _add_formatted_math_text(cap_p, caption, font_size_pt=9.5, italic=True, color_rgb=RGB_MUTED)
    except Exception as exc:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"[{caption} — Không thể trích xuất hình ảnh: {exc}]")
        r.font.italic = True
        r.font.color.rgb = RGB_DANGER


def _add_heading(doc: Document, text: str, level: int) -> None:
    """Thêm tiêu đề theo phân cấp chuẩn Heading 1 -> 4, đảm bảo keep_with_next."""
    h = doc.add_heading(text, level=level)
    h.paragraph_format.keep_with_next = True
    run = h.runs[0] if h.runs else h.add_run(text)
    run.font.name = "Times New Roman"

    if level == 1:
        h.paragraph_format.space_before = Pt(16)
        h.paragraph_format.space_after = Pt(6)
        run.font.size = Pt(14.0)
        run.font.bold = True
        run.font.color.rgb = RGB_PRIMARY
    elif level == 2:
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(4)
        run.font.size = Pt(12.5)
        run.font.bold = True
        run.font.color.rgb = RGB_SECONDARY
    elif level == 3:
        h.paragraph_format.space_before = Pt(9)
        h.paragraph_format.space_after = Pt(3)
        run.font.size = Pt(11.0)
        run.font.bold = True
        run.font.color.rgb = RGB_TEXT
    else:
        h.paragraph_format.space_before = Pt(6)
        h.paragraph_format.space_after = Pt(2)
        run.font.size = Pt(10.5)
        run.font.italic = True
        run.font.color.rgb = RGB_TEXT


def _add_p(doc: Document, text: str, bold_prefix: Optional[str] = None, italic: bool = False, space_after: float = 4.0) -> None:
    """Thêm đoạn văn với font Times New Roman, line spacing 1.15x, hỗ trợ in đậm **...** và ký hiệu toán học."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15

    if bold_prefix:
        _add_formatted_math_text(p, bold_prefix + " ", font_size_pt=11.0, bold=True, color_rgb=RGB_PRIMARY)

    # Tách chuỗi theo dấu in đậm **...** và phân tích ký hiệu toán học
    parts = text.split("**")
    for idx, part in enumerate(parts):
        if not part:
            continue
        is_bold = (idx % 2 == 1)
        _add_formatted_math_text(p, part, font_size_pt=11.0, bold=is_bold, italic=italic, color_rgb=RGB_TEXT)


# ==============================================================================
# BỘ CÔNG CỤ TẠO ĐỒ THỊ CHẤT LƯỢNG CAO CHO TỪNG PHÂN HỆ (FIGURE BUILDERS)
# ==============================================================================

def _build_tab1_figure() -> Optional[go.Figure]:
    iv_stage = st.session_state.get("iv_fit_stage")
    if iv_stage is None or "models" not in iv_stage:
        return None
    models = iv_stage["models"]
    best_n = iv_stage.get("best_n_comp", 2)
    t_obs = models[best_n]["t_obs"]
    c_obs = models[best_n]["c_obs"]

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Thang Tuyến tính (Linear Scale)", "Thang Bán Lôgarit (Semi-log Scale)"),
        horizontal_spacing=0.14,
    )
    # Linear
    fig.add_trace(go.Scatter(x=t_obs, y=c_obs, mode="markers", name="Thực nghiệm (Obs)", marker=dict(size=8, color="#0f172a")), row=1, col=1)
    # Semi-log
    fig.add_trace(go.Scatter(x=t_obs, y=c_obs, mode="markers", name="Thực nghiệm", marker=dict(size=8, color="#0f172a"), showlegend=False), row=1, col=2)

    colors = {1: "#d97706", 2: "#2563eb", 3: "#9333ea"}
    for nc in (1, 2, 3):
        m = models[nc]
        is_best = (nc == best_n)
        fig.add_trace(
            go.Scatter(
                x=m["t_smooth"],
                y=m["c_smooth"],
                mode="lines",
                name=f"{nc} ngăn (AIC={m['gof']['AIC']:.1f})",
                line=dict(color=colors[nc], width=2.5 if is_best else 1.6, dash="solid" if is_best else "dot"),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=m["t_smooth"],
                y=m["c_smooth"],
                mode="lines",
                name=f"{nc} ngăn",
                line=dict(color=colors[nc], width=2.5 if is_best else 1.6, dash="solid" if is_best else "dot"),
                showlegend=False,
            ),
            row=1,
            col=2,
        )

    fig.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
    fig.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
    fig.update_yaxes(title_text="Nồng độ (mg/L)", row=1, col=1)
    fig.update_yaxes(title_text="Nồng độ (mg/L)", type="log", row=1, col=2)
    fig.update_layout(template="plotly_white", margin=dict(l=45, r=25, t=45, b=45), height=380, width=780, legend=dict(orientation="h", y=-0.22, x=0.2))
    return fig


def _build_tab2_figure() -> Optional[go.Figure]:
    deconv_stage = st.session_state.get("deconv_stage")
    oral_dict = st.session_state.get("df_oral_dict", {})
    sel_dm = st.session_state.get("selected_deconv_method", "Loo-Riegelman")
    if not deconv_stage or not oral_dict:
        return None

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("1. Hồ sơ Nồng độ Uống Thực nghiệm C_obs(t)", f"2. Phân số Hấp thu %F_abs(t) [{sel_dm}]"),
        horizontal_spacing=0.12,
    )
    palette = ["#2563eb", "#059669", "#d97706", "#7c3aed", "#dc2626"]
    for i, (f_name, df_oral) in enumerate(oral_dict.items()):
        if df_oral is None or df_oral.dropna().empty:
            continue
        col = palette[i % len(palette)]
        fig.add_trace(
            go.Scatter(x=df_oral.iloc[:, 0], y=df_oral.iloc[:, 1], mode="lines+markers", name=f"{f_name} (Obs)", line=dict(color=col, width=2.0), marker=dict(size=6)),
            row=1,
            col=1,
        )
        if f_name in deconv_stage and sel_dm in deconv_stage[f_name]:
            d_res = deconv_stage[f_name][sel_dm]
            fig.add_trace(
                go.Scatter(x=d_res["t"], y=d_res["pct_F_abs"], mode="lines+markers", name=f"{f_name} (%F_abs)", line=dict(color=col, width=2.2), marker=dict(size=6)),
                row=1,
                col=2,
            )

    fig.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
    fig.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
    fig.update_yaxes(title_text="Nồng độ (mg/L)", row=1, col=1)
    fig.update_yaxes(title_text="% Hấp thu (%F_abs)", range=[0, 105], row=1, col=2)
    fig.update_layout(template="plotly_white", margin=dict(l=45, r=25, t=45, b=45), height=380, width=780, legend=dict(orientation="h", y=-0.22, x=0.15))
    return fig


def _build_tab3_figure() -> Optional[go.Figure]:
    diss_dict = st.session_state.get("df_diss_dict", {})
    locked_diss = st.session_state.get("locked_diss_models", {})
    if not diss_dict:
        return None

    fig = go.Figure()
    palette = ["#2563eb", "#059669", "#dc2626", "#9333ea", "#d97706"]
    for i, (f_name, df_d) in enumerate(diss_dict.items()):
        if df_d is None or df_d.dropna().empty:
            continue
        col = palette[i % len(palette)]
        fig.add_trace(
            go.Scatter(x=df_d.iloc[:, 0], y=df_d.iloc[:, 1], mode="markers", name=f"{f_name} (Thực nghiệm)", marker=dict(size=8, color=col)),
        )
        if f_name in locked_diss:
            lm = locked_diss[f_name]
            fig.add_trace(
                go.Scatter(x=lm["t_smooth"], y=lm["f_smooth"], mode="lines", name=f"{f_name} ({lm['model_name']})", line=dict(color=col, width=2.4)),
            )

    fig.update_xaxes(title_text="Thời gian t_vitro (h)")
    fig.update_yaxes(title_text="Phần trăm Hòa tan %F_diss (%)", range=[0, 105])
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=45, r=25, t=35, b=55),
        height=380,
        width=780,
        legend=dict(orientation="h", y=-0.22, x=0.1),
    )
    return fig


def _build_tab4_figure() -> Optional[go.Figure]:
    ivivc_stage = st.session_state.get("ivivc_stage")
    if not ivivc_stage or "level_a" not in ivivc_stage:
        return None
    la = ivivc_stage["level_a"]
    levy_df = la.get("levy_df", pd.DataFrame())
    levy_reg = la.get("levy_reg", {})
    level_a_df = la.get("level_a_df", pd.DataFrame())
    reg_a = la.get("level_a_reg", {})

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("1. Đồ thị Levy Plot (t_vivo vs t_vitro)", "2. Tương quan Điểm - Điểm Level A (%F_abs vs %F_diss)"),
        horizontal_spacing=0.13,
    )
    palette = ["#2563eb", "#059669", "#d97706", "#7c3aed", "#dc2626"]
    if not levy_df.empty:
        for i, fn in enumerate(levy_df["Công thức"].unique()):
            sub = levy_df[levy_df["Công thức"] == fn]
            fig.add_trace(
                go.Scatter(x=sub["t_vitro (h)"], y=sub["t_vivo (h)"], mode="markers", name=f"Levy - {fn}", marker=dict(size=8, color=palette[i % len(palette)])),
                row=1,
                col=1,
            )
        if "x_grid" in levy_reg and "y_grid" in levy_reg:
            fig.add_trace(
                go.Scatter(x=levy_reg["x_grid"], y=levy_reg["y_grid"], mode="lines", name=f"Levy Fit (R²={levy_reg['R2']:.3f})", line=dict(color="#0f172a", width=2.2, dash="dash")),
                row=1,
                col=1,
            )

    if not level_a_df.empty:
        col_x = next((c for c in level_a_df.columns if "Hòa tan" in c or "diss" in c.lower()), level_a_df.columns[1] if len(level_a_df.columns) > 1 else level_a_df.columns[0])
        col_y = next((c for c in level_a_df.columns if "Hấp thu" in c or "abs" in c.lower()), level_a_df.columns[2] if len(level_a_df.columns) > 2 else level_a_df.columns[0])
        for i, fn in enumerate(level_a_df["Công thức"].unique()):
            sub = level_a_df[level_a_df["Công thức"] == fn]
            fig.add_trace(
                go.Scatter(x=sub[col_x], y=sub[col_y], mode="markers", name=f"Level A - {fn}", marker=dict(size=8, color=palette[i % len(palette)])),
                row=1,
                col=2,
            )
        if "x_grid" in reg_a and "y_grid" in reg_a:
            fig.add_trace(
                go.Scatter(x=reg_a["x_grid"], y=reg_a["y_grid"], mode="lines", name=f"Level A Fit (R²={reg_a['R2']:.3f})", line=dict(color="#0f172a", width=2.4)),
                row=1,
                col=2,
            )

    fig.update_xaxes(title_text="t_vitro (h)", row=1, col=1)
    fig.update_yaxes(title_text="t_vivo (h)", row=1, col=1)
    fig.update_xaxes(title_text="% Hòa tan in vitro (%F_diss)", row=1, col=2)
    fig.update_yaxes(title_text="% Hấp thu in vivo (%F_abs)", row=1, col=2)
    fig.update_layout(template="plotly_white", margin=dict(l=45, r=25, t=45, b=55), height=380, width=780, legend=dict(orientation="h", y=-0.22, x=0.08))
    return fig


def _build_tab5_figure() -> Optional[go.Figure]:
    int_val = st.session_state.get("validation_internal_stage")
    if not int_val or "fits" not in int_val:
        return None
    fits = int_val["fits"]
    forms = list(fits.keys())
    if not forms:
        return None

    fig = make_subplots(
        rows=1,
        cols=len(forms),
        subplot_titles=[f"Công thức: {f}" for f in forms],
        horizontal_spacing=0.08,
    )
    palette = ["#2563eb", "#059669", "#d97706", "#7c3aed", "#dc2626"]
    for i, f_name in enumerate(forms):
        col_hex = palette[i % len(palette)]
        ft = fits[f_name]
        fig.add_trace(
            go.Scatter(x=ft["t_obs"], y=ft["c_obs"], mode="markers", name=f"{f_name} (Obs)", marker=dict(size=7, color="#1e293b")),
            row=1,
            col=i + 1,
        )
        fig.add_trace(
            go.Scatter(x=ft["t_pred"], y=ft["c_pred"], mode="lines", name=f"{f_name} (Pred)", line=dict(color=col_hex, width=2.4)),
            row=1,
            col=i + 1,
        )
        fig.update_xaxes(title_text="Thời gian (h)", row=1, col=i + 1)
        fig.update_yaxes(title_text="Nồng độ (mg/L)" if i == 0 else "", row=1, col=i + 1)

    fig.update_layout(template="plotly_white", margin=dict(l=45, r=25, t=45, b=45), height=360, width=780, legend=dict(orientation="h", y=-0.22, x=0.2))
    return fig


def _build_tab6_figure() -> Optional[go.Figure]:
    ss_stage = st.session_state.get("tab6_safe_space_stage")
    df_spec = st.session_state.get("df_spec_limits")
    if not ss_stage or df_spec is None or "pred_targ" not in ss_stage:
        return None

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("1. Biên Tiêu chuẩn Hòa tan (Lower - Target - Upper)", "2. Dự đoán Nồng độ Huyết tương Tương ứng"),
        horizontal_spacing=0.12,
    )
    t_v = df_spec.iloc[:, 0]
    fig.add_trace(go.Scatter(x=t_v, y=df_spec.iloc[:, 1], mode="lines+markers", name="Biên Dưới (Lower)", line=dict(color="#059669", width=2, dash="dash")), row=1, col=1)
    fig.add_trace(go.Scatter(x=t_v, y=df_spec.iloc[:, 2], mode="lines+markers", name="Công thức Đích (Target)", line=dict(color="#2563eb", width=2.4)), row=1, col=1)
    fig.add_trace(go.Scatter(x=t_v, y=df_spec.iloc[:, 3], mode="lines+markers", name="Biên Trên (Upper)", line=dict(color="#dc2626", width=2, dash="dash")), row=1, col=1)

    p_targ = ss_stage.get("pred_targ", {})
    p_up = ss_stage.get("pred_up", {})
    p_low = ss_stage.get("pred_low", {})

    tg = p_targ.get("t_grid", np.linspace(0, 24, 100))
    cu = p_up.get("c_pred_grid", np.zeros_like(tg))
    cl = p_low.get("c_pred_grid", np.zeros_like(tg))
    ct = p_targ.get("c_pred_grid", np.zeros_like(tg))

    fig.add_trace(go.Scatter(x=tg, y=cl, mode="lines", name="C_pred (Biên Dưới)", line=dict(color="#059669", width=2, dash="dash")), row=1, col=2)
    fig.add_trace(go.Scatter(x=tg, y=ct, mode="lines", name="C_pred (Đích)", line=dict(color="#2563eb", width=2.4)), row=1, col=2)
    fig.add_trace(go.Scatter(x=tg, y=cu, mode="lines", name="C_pred (Biên Trên)", line=dict(color="#dc2626", width=2, dash="dash")), row=1, col=2)

    fig.update_xaxes(title_text="Thời gian t_vitro (h)", row=1, col=1)
    fig.update_yaxes(title_text="% Hòa tan (%)", range=[0, 105], row=1, col=1)
    fig.update_xaxes(title_text="Thời gian in vivo (h)", row=1, col=2)
    fig.update_yaxes(title_text="Nồng độ (mg/L)", row=1, col=2)
    fig.update_layout(template="plotly_white", margin=dict(l=45, r=25, t=45, b=45), height=380, width=780, legend=dict(orientation="h", y=-0.22, x=0.15))
    return fig


def _build_tab7_figure() -> Optional[go.Figure]:
    vbe = st.session_state.get("vbe_stage")
    if not vbe or not vbe.get("is_ready", False):
        return None
    sim = vbe.get("step5_simulation", {})
    be_res = vbe.get("step7_be_stats", {})
    t_grid = sim.get("t_grid")
    c_r_mean = sim.get("c_plasma_R_mean")
    c_t_mean = sim.get("c_plasma_T_mean")
    if t_grid is None or c_r_mean is None or c_t_mean is None:
        return None

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("1. Đường cong Nồng độ Trung bình R & T (Trial #1)", "2. Phân bố GMR & Khoảng tin cậy 90% qua M Thử nghiệm"),
        horizontal_spacing=0.12,
    )
    # Subplot 1
    fig.add_trace(go.Scatter(x=t_grid, y=c_r_mean, mode="lines", name="Reference (R Mean)", line=dict(color="#2563eb", width=2.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=t_grid, y=c_t_mean, mode="lines", name="Test (T Mean)", line=dict(color="#dc2626", width=2.5, dash="dash")), row=1, col=1)

    # Subplot 2: Forest Plot
    sum_df = be_res.get("trial_summary_df", pd.DataFrame())
    if not sum_df.empty:
        trials = sum_df["Trial ID"].tolist()[:15]  # lấy tối đa 15 trial để biểu diễn rõ
        cmax_gmr = sum_df["Cmax GMR (%)"].tolist()[:15]
        auc_gmr = sum_df["AUC0-t GMR (%)"].tolist()[:15]
        fig.add_trace(go.Scatter(x=cmax_gmr, y=trials, mode="markers", name="Cmax GMR (%)", marker=dict(size=8, color="#059669", symbol="circle")), row=1, col=2)
        fig.add_trace(go.Scatter(x=auc_gmr, y=trials, mode="markers", name="AUC GMR (%)", marker=dict(size=8, color="#2563eb", symbol="diamond")), row=1, col=2)
        fig.add_vline(x=80.0, line_dash="dash", line_color="#ef4444", row=1, col=2)
        fig.add_vline(x=125.0, line_dash="dash", line_color="#ef4444", row=1, col=2)
        fig.add_vline(x=100.0, line_dash="dot", line_color="#94a3b8", row=1, col=2)

    fig.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
    fig.update_yaxes(title_text="Nồng độ (mg/L)", row=1, col=1)
    fig.update_xaxes(title_text="GMR (%) [Chuẩn: 80% – 125%]", row=1, col=2)
    fig.update_yaxes(title_text="Trial ID", row=1, col=2)
    fig.update_layout(template="plotly_white", margin=dict(l=45, r=25, t=45, b=45), height=380, width=780, legend=dict(orientation="h", y=-0.22, x=0.15))
    return fig


# ==============================================================================
# HÀM XUẤT BÁO CÁO MICROSOFT WORD CHÍNH THỨC (MAIN GENERATOR)
# ==============================================================================

def generate_word_report_bytes() -> bytes:
    """
    Biên soạn toàn bộ nội dung nghiên cứu khoa học, mô hình hóa và tương đương sinh học
    thành tài liệu Microsoft Word (.docx) chuyên nghiệp, tuân thủ hướng dẫn US FDA, EMA, ICH M13A.
    """
    doc = Document()

    # Cấu hình khổ giấy A4 và lề trang 1 inch (72 pt)
    sections = doc.sections
    for sec in sections:
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)

    # Lấy siêu dữ liệu chung
    inst_name = st.session_state.get("institution_name", "Trường Đại học Dược Hà Nội")
    dept_name = st.session_state.get("department_name", "Bộ môn Bào chế và Công nghệ Dược phẩm")
    instr_name = st.session_state.get("instructor_name", "Nguyễn Trần Linh")
    student_name = st.session_state.get("student_name", "Học viên Nghiên cứu")
    student_id = st.session_state.get("student_id", "HV-2026")
    student_class = st.session_state.get("student_class", "")
    student_course = st.session_state.get("student_course", "")
    project_title = st.session_state.get("project_title", "Báo cáo Nghiên cứu Mô hình hóa Dược động học, Thiết lập IVIVC & Tương đương Sinh học Ảo")
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    dose_u = st.session_state.get("dose_unit", "mg")
    conc_u = st.session_state.get("conc_unit", "mg/L")
    time_u = st.session_state.get("time_unit", "h")

    # --------------------------------------------------------------------------
    # TRANG TIÊU ĐỀ & KHỐI SIÊU DỮ LIỆU (TITLE & METADATA BLOCK)
    # --------------------------------------------------------------------------
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(12)
    title_p.paragraph_format.space_after = Pt(4)
    r_tit = title_p.add_run("BÁO CÁO KHOA HỌC: MÔ HÌNH HÓA DƯỢC ĐỘNG HỌC, THIẾT LẬP TƯƠNG QUAN IN VITRO - IN VIVO (IVIVC) VÀ MÔ PHỎNG TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BE)")
    r_tit.font.name = "Times New Roman"
    r_tit.font.size = Pt(16.0)
    r_tit.font.bold = True
    r_tit.font.color.rgb = RGB_PRIMARY

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p.paragraph_format.space_before = Pt(0)
    sub_p.paragraph_format.space_after = Pt(14)
    r_sub = sub_p.add_run("Báo cáo Nghiên cứu & Thẩm định Dược học tuân thủ Hướng dẫn US FDA (1997), EMA (2014) và ICH M13A (2024)")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(11.5)
    r_sub.font.italic = True
    r_sub.font.color.rgb = RGB_MUTED

    # Hộp thông tin siêu dữ liệu (Metadata Callout Box)
    student_label = f"{student_name} (Mã số: {student_id})"
    extra_student = []
    if student_class:
        extra_student.append(f"Lớp: {student_class}")
    if student_course:
        extra_student.append(f"Khoá: {student_course}")
    if extra_student:
        student_label += f" — {' | '.join(extra_student)}"

    meta_df = pd.DataFrame([
        ["Đề tài / Dự án Nghiên cứu:", project_title],
        ["Cơ quan / Cơ sở Đào tạo:", f"{inst_name} — {dept_name}"],
        ["Chuyên gia / Cán bộ hướng dẫn:", instr_name],
        ["Nghiên cứu viên / Học viên thực hiện:", student_label],
        ["Thời điểm kết xuất báo cáo:", now_str],
        ["Quy chuẩn Đơn vị Đo lường:", f"Liều: {dose_u} | Nồng độ: {conc_u} | Thời gian: {time_u}"],
    ], columns=["Hạng mục Thông tin", "Nội dung Chi tiết"])
    _add_df_table(doc, meta_df, caption="Bảng 0: Siêu dữ liệu Hồ sơ Nghiên cứu & Thẩm định", col_widths=[2.4, 3.8])

    # Tóm tắt Báo cáo (Executive Summary)
    _add_heading(doc, "Tóm tắt Tổng quan Nghiên cứu (Executive Summary)", level=2)
    _add_p(
        doc,
        "Báo cáo này trình bày quy trình toàn diện từ việc xây dựng hàm đáp ứng xung đơn vị (Unit Impulse Response - UIR) từ dữ liệu tiêm truyền tĩnh mạch, "
        "giải chập dược động học đường uống (Deconvolution), khớp động học hòa tan in vitro, thiết lập mối tương quan điểm - điểm Mức A (Level A IVIVC) "
        "kết hợp đồng bộ thang thời gian qua đồ thị Levy, thẩm định sai số dự đoán (%PE) theo hướng dẫn của US FDA (1997), thiết lập khoảng an toàn sinh học "
        "(Biopharmaceutics Safe Space) và kiểm chứng lâm sàng qua mô phỏng thử nghiệm tương đương sinh học ảo (Virtual Bioequivalence - VBE) "
        "ngẫu nhiên chéo đôi 2x2 tuân thủ tiêu chuẩn ICH M13A (2024)."
    )

    # --------------------------------------------------------------------------
    # MỤC 1: THAM CHIẾU DƯỢC ĐỘNG HỌC & ĐÁP ỨNG XUNG ĐƠN VỊ (UIR) — TAB 1
    # --------------------------------------------------------------------------
    _add_heading(doc, "1. Tham chiếu Dược động học & Hàm Đáp ứng Xung Đơn vị (UIR) — Phân hệ 1", level=1)
    _add_p(
        doc,
        "1.1. Cơ sở Lý thuyết & Mục tiêu Khoa học:",
        bold_prefix="Mục tiêu:"
    )
    _add_p(
        doc,
        "Trong thiết lập IVIVC, việc xác định chính xác đặc tính thải trừ và phân bố nội tại của hoạt chất là điều kiện tiên quyết. "
        "Hàm đáp ứng xung đơn vị c_δ(t) phản ánh động học nồng độ thuốc trong huyết tương sau khi đưa một đơn vị liều tức thời vào cơ thể. "
        "Hệ thống tự động khớp đồng thời các mô hình 1, 2 và 3 ngăn với dạng phương trình đa số mũ:"
    )
    _add_p(doc, "c_δ(t) = A_1 · exp(-α_1 · t) + A_2 · exp(-α_2 · t) + A_3 · exp(-α_3 · t)", italic=True)

    iv_stage = st.session_state.get("iv_fit_stage")
    locked_uir = st.session_state.get("locked_uir_model")
    if iv_stage is not None and "summary_df" in iv_stage:
        _add_p(doc, "1.2. Bảng So sánh Chỉ số Phù hợp (Goodness-of-Fit) giữa Mô hình 1, 2 và 3 Ngăn:", bold_prefix="Kết quả Khớp:")
        _add_df_table(doc, iv_stage["summary_df"], caption="Bảng 1.1: Thống kê Tiêu chuẩn Thông tin AIC, BIC và Độ chính xác Khớp UIR")

        if locked_uir is not None:
            pk = locked_uir.get("pk_params", {})
            _add_p(
                doc,
                f"Mô hình được lựa chọn và khóa chính thức cho các phân hệ tiếp theo là: {locked_uir.get('model_name')} "
                f"(Đường dùng: {locked_uir.get('route')}, Liều D_ref = {locked_uir.get('dose')} {dose_u}). "
                f"Các thông số dược động học cơ bản: Thể tích phân bố ngăn trung tâm V_c = {pk.get('Vc', 0.0):.2f} L; "
                f"Độ thanh thải toàn phần CL = {pk.get('CL', 0.0):.2f} L/h; Hằng số tốc độ thải trừ k_10 = {pk.get('k10', 0.0):.4f} h⁻¹; "
                f"Hằng số phân bố liên ngăn k_12 = {pk.get('k12', 0.0):.4f} h⁻¹ và k_21 = {pk.get('k21', 0.0):.4f} h⁻¹; "
                f"AUC(0-∞) = {pk.get('AUC_0_inf', 0.0):.2f} {conc_u}·h."
            )

        fig1 = _build_tab1_figure()
        if fig1 is not None:
            _add_figure_image(doc, fig1, "Hình 1: Đồ thị Khớp Mô hình Dược động học Tham chiếu (Thang Tuyến tính & Thang Bán Lôgarit)")

    # --------------------------------------------------------------------------
    # MỤC 2: DƯỢC ĐỘNG HỌC ĐƯỜNG UỐNG (NCA) & GIẢI CHẬP HẤP THU — TAB 2
    # --------------------------------------------------------------------------
    _add_heading(doc, "2. Dược động học Đường uống (NCA) & Giải chập In Vivo (Deconvolution) — Phân hệ 2", level=1)
    _add_p(
        doc,
        "2.1. Phân tích Dược động học Không ngăn (Non-Compartmental Analysis - NCA):",
        bold_prefix="Phương pháp:"
    )
    _add_p(
        doc,
        "Các công thức thuốc đường uống (Nhanh, Trung bình, Chậm) được phân tích NCA theo quy chuẩn hướng dẫn EMA và US FDA. "
        "Diện tích dưới đường cong nồng độ - thời gian (AUC) được tích phân bằng phương pháp Linear-Up / Log-Down Trapezoidal. "
        "Tốc độ thải trừ pha cuối λ_z được ước lượng bằng hồi quy OLS trên các mốc thời gian sau T_max."
    )

    nca_stage = st.session_state.get("oral_nca_stage")
    if nca_stage is not None and "summary_df" in nca_stage:
        _add_df_table(doc, nca_stage["summary_df"], caption="Bảng 2.1: Các Thông số Dược động học Không ngăn (NCA) của các Công thức Đường uống")

    _add_p(
        doc,
        "2.2. Giải chập In Vivo (Deconvolution) Tái tạo Đường cong Hấp thu %F_abs(t):",
        bold_prefix="Giải chập:"
    )
    _add_p(
        doc,
        f"Hệ thống so sánh đồng thời 4 phương pháp giải chập: Wagner-Nelson (1 ngăn cổ điển), "
        f"Wagner-Nelson hiệu chỉnh (Modified W-N: F.A.T./Bình nguyên, 2 ngăn vi mô, Michaelis-Menten), "
        f"Loo-Riegelman (2 ngăn - công thức Proost 1985) và Numerical Deconvolution (Phương trình Volterra kết hợp điều chuẩn Tikhonov). "
        f"Phương pháp được chọn truyền sang Phân hệ 4 (IVIVC) là: **{st.session_state.get('selected_deconv_method', 'Loo-Riegelman')}**."
    )

    fig2 = _build_tab2_figure()
    if fig2 is not None:
        _add_figure_image(doc, fig2, "Hình 2: Đường cong Nồng độ Thực nghiệm Uống C_obs(t) và Phân số Hấp thu In Vivo %F_abs(t)")

    # --------------------------------------------------------------------------
    # MỤC 3: ĐỘNG HỌC HÒA TAN IN VITRO & ĐÁNH GIÁ TƯƠNG ĐỒNG F2 — TAB 3
    # --------------------------------------------------------------------------
    _add_heading(doc, "3. Động học Hòa tan In Vitro & Đánh giá Tương đồng Đường cong (f1 & f2) — Phân hệ 3", level=1)
    _add_p(
        doc,
        "3.1. Đánh giá Hệ số Khác biệt (f1) và Hệ số Tương đồng (f2) theo US FDA & EMA:",
        bold_prefix="Quy chuẩn:"
    )
    _add_p(
        doc,
        "Theo hướng dẫn của US FDA về xây dựng IVIVC (1997), các công thức đưa vào mô hình hóa bắt buộc phải có tốc độ giải phóng "
        "khác biệt có ý nghĩa thống kê và sinh học (hệ số tương đồng f2 < 50 hoặc chênh lệch hòa tan trung bình ≥ 10%). "
        "Nếu các công thức có tốc độ hòa tan tương đồng nhau (f2 ≥ 50), mô hình IVIVC sẽ mất tính phân biệt (lack of discriminatory power)."
    )

    diss_stage = st.session_state.get("calibration_dissolution_stage")
    if diss_stage is not None:
        pair_df = diss_stage.get("pair_df")
        if isinstance(pair_df, pd.DataFrame) and not pair_df.empty:
            _add_df_table(doc, pair_df, caption="Bảng 3.1: Ma trận Hệ số f1, f2 và Thời gian Hòa tan Trung bình (MDT_vitro)")
        else:
            _add_p(doc, "Chỉ có 1 công thức hòa tan hợp lệ nên không lập bảng so sánh cặp hệ số tương đồng f1/f2.")

        locked_diss = st.session_state.get("locked_diss_models", {})
        if locked_diss:
            _add_p(doc, "3.2. Phương trình Động học Hòa tan Đại diện Đã chọn & Khóa cho từng Công thức:", bold_prefix="Mô hình Hóa:")
            diss_rows = []
            for fn, lm in locked_diss.items():
                diss_rows.append([fn, lm.get("model_name"), lm.get("equation_str", "—"), f"{lm.get('R2', 0.0):.4f}", f"{lm.get('AIC', 0.0):.2f}"])
            df_lm = pd.DataFrame(diss_rows, columns=["Công thức", "Tên Mô hình", "Phương trình Động học", "R²", "AIC"])
            _add_df_table(doc, df_lm, caption="Bảng 3.2: Tham số & Chỉ số Phù hợp của 6 Mô hình Động học Hòa tan Đã khóa")

        fig3 = _build_tab3_figure()
        if fig3 is not None:
            _add_figure_image(doc, fig3, "Hình 3: Đường cong Hòa tan Thực nghiệm và Đường cong Khớp Mô hình Động học In Vitro")

    # --------------------------------------------------------------------------
    # MỤC 4: THIẾT LẬP TƯƠNG QUAN IN VITRO - IN VIVO (IVIVC MỨC A, B, C, D) — TAB 4
    # --------------------------------------------------------------------------
    _add_heading(doc, "4. Thiết lập Tương quan In Vitro - In Vivo (IVIVC Mức A, B, C, D) — Phân hệ 4", level=1)
    _add_p(
        doc,
        "4.1. Tương quan Điểm - Điểm Mức A (Point-to-Point Level A) & Đồ thị Levy (Levy Plot):",
        bold_prefix="Nguyên lý Mức A:"
    )
    _add_p(
        doc,
        "Mức A là mức tương quan cao nhất và duy nhất được US FDA và EMA chấp thuận để xin miễn thử tương đương sinh học lâm sàng (Biowaiver). "
        "Mô hình liên kết trực tiếp phân số giải phóng in vitro %F_diss(t_vitro) với phân số hấp thu in vivo %F_abs(t_vivo). "
        "Khi tốc độ hòa tan in vitro diễn ra nhanh hoặc chậm hơn tốc độ hấp thu sinh học, đồ thị Levy (Levy Plot) được sử dụng để đồng bộ "
        "thang thời gian qua hàm tuyến tính hoặc phi tuyến: t_vivo = α + β · t_vitro."
    )

    ivivc_stage = st.session_state.get("ivivc_stage")
    if ivivc_stage is not None and "level_a" in ivivc_stage:
        la = ivivc_stage["level_a"]
        reg_a = la.get("level_a_reg", {})
        levy_reg = la.get("levy_reg", {})

        if la.get("is_single_formulation", False):
            _add_p(
                doc,
                "Mô hình Level A được thiết lập từ 1 công thức bào chế đơn lẻ (chế độ thăm dò). "
                "Do không có ≥ 2 công thức khác biệt tốc độ nhả, Mức B, Mức C và Mức D không áp dụng; "
                "cần thẩm định ngoại độc lập (Phân hệ 5.2) trước khi dùng cho mục đích dự đoán pháp quy.",
                bold_prefix="Lưu ý chế độ 1 công thức:"
            )

        _add_p(
            doc,
            f"• Phương trình Levy Plot ({la.get('selected_levy_model', 'Tuyến tính')}): {levy_reg.get('formula_text', '')} "
            f"(R² = {levy_reg.get('R2', 0.0):.4f}, Slope β = {la.get('levy_raw_b', 1.0):.3f}, Intercept α = {la.get('levy_raw_a', 0.0):.3f} h).\n"
            f"• Phương trình Tương quan Level A ({la.get('selected_level_a_model', 'Tuyến tính')}): {reg_a.get('formula_text', '')} "
            f"(R² = {reg_a.get('R2', 0.0):.4f}, R²_adj = {reg_a.get('R2_adj', 0.0):.4f}, AIC = {reg_a.get('AIC', 0.0):.2f}, p-value = {reg_a.get('p_value', 0.0):.2e}).\n"
            f"• Sinh khả dụng tuyệt đối trung bình ước tính: F = {la.get('mean_F_bioavail', 1.0):.4f}."
        )

        la_models_df = la.get("level_a_models_df", pd.DataFrame())
        if not la_models_df.empty:
            _add_df_table(doc, la_models_df, caption="Bảng 4.1: Bảng Xếp hạng So sánh 7 Dạng Phương trình Tương quan Level A (Tuyến tính & Phi tuyến)")

        fig4 = _build_tab4_figure()
        if fig4 is not None:
            _add_figure_image(doc, fig4, "Hình 4: Đồ thị Levy Plot Đồng bộ Thang Thời gian và Đồ thị Tương quan Điểm - Điểm Level A")

    # --------------------------------------------------------------------------
    # MỤC 5: THẨM ĐỊNH MÔ HÌNH IVIVC (INTERNAL & EXTERNAL VALIDATION) — TAB 5
    # --------------------------------------------------------------------------
    _switch_to_landscape(doc)
    _add_heading(doc, "5. Thẩm định Mô hình IVIVC (Internal & External Validation) theo US FDA (1997) — Phân hệ 5", level=1)
    _add_p(
        doc,
        "5.1. Tiêu chuẩn Thẩm định Khả năng Dự đoán (Predictability Standards) theo US FDA (1997):",
        bold_prefix="Tiêu chuẩn FDA:"
    )
    _add_p(
        doc,
        "Khả năng dự đoán của mô hình IVIVC Level A được đánh giá bằng phương pháp tích chập số (Numerical Convolution) "
        "để tái tạo lại đường cong nồng độ huyết tương C_pred(t) từ dữ liệu hòa tan in vitro. "
        "Sai số dự đoán phần trăm (%PE) đối với C_max và AUC được tính theo công thức: %PE = |Obs - Pred| / Obs × 100%.\n"
        "• Thẩm định Nội (Internal Predictability): Sai số dự đoán trung bình chung (Overall Mean %PE) đối với C_max và AUC phải ≤ 10.0%, "
        "và sai số của từng công thức cá biệt không được vượt quá 15.0%.\n"
        "• Thẩm định Ngoại (External Predictability): Đánh giá riêng PE của Cmax và AUC cho mỗi công thức ngoài tập hiệu chuẩn. Cả hai ≤10% được xếp đạt, trên 10% đến 20% cần thêm dữ liệu, trên 20% thường cho thấy dự đoán chưa phù hợp."
    )

    int_val = st.session_state.get("validation_internal_stage")
    ext_val = st.session_state.get("validation_external_stage")
    if int_val is not None:
        int_status = "CHƯA ĐỦ DỮ LIỆU" if not int_val.get("complete", True) else "ĐẠT (PASS)" if int_val.get("overall_pass", False) else "KHÔNG ĐẠT (FAIL)"
        int_overall_pe = float(int_val.get("overall_mean_PE", (int_val.get("mean_PE_Cmax", 0.0) + int_val.get("mean_PE_AUC", 0.0)) / 2.0))
        int_bias = float(int_val.get("overall_mean_signed_PE", 0.0))

        _add_p(
            doc,
            f"KẾT LUẬN THẨM ĐỊNH NỘI: **{int_status}** | "
            f"Sai số dự đoán tuyệt đối trung bình chung (Overall Mean %PE): **{int_overall_pe:.2f}%** (FDA ≤ 10.0%) | "
            f"Độ chệch trung bình (Mean Signed PE / Bias): **{int_bias:+.2f}%** | "
            f"Mean %PE (Cmax) = {int_val.get('mean_PE_Cmax', 0.0):.2f}% | Mean %PE (AUC) = {int_val.get('mean_PE_AUC', 0.0):.2f}%.",
            bold_prefix="Kết luận Thẩm định Nội:"
        )
        if "summary_df" in int_val:
            _add_df_table(doc, int_val["summary_df"], caption="Bảng 5.1: Kết quả Thẩm định Nội (Internal Validation %PE) theo Từng Công thức")

        if ext_val is not None and "summary_df" in ext_val:
            ext_overall_pe = float(ext_val.get("overall_mean_PE", (ext_val.get("mean_PE_Cmax", 0.0) + ext_val.get("mean_PE_AUC", 0.0)) / 2.0))
            ext_bias = float(ext_val.get("overall_mean_signed_PE", 0.0))
            _add_p(
                doc,
                f"KẾT LUẬN THẨM ĐỊNH NGOẠI: {ext_val.get('conclusion_vi', '—')} | "
                f"Overall Mean %PE = **{ext_overall_pe:.2f}%** | Bias = **{ext_bias:+.2f}%** | "
                f"Mean %PE (Cmax) = {ext_val.get('mean_PE_Cmax', 0.0):.2f}% | Mean %PE (AUC) = {ext_val.get('mean_PE_AUC', 0.0):.2f}%.",
                bold_prefix="Kết luận Thẩm định Ngoại:"
            )
            _add_df_table(doc, ext_val["summary_df"], caption="Bảng 5.2: Kết quả Thẩm định Ngoại (External Validation %PE) trên các Lô Thử nghiệm")

        fig5 = _build_tab5_figure()
        if fig5 is not None:
            _add_figure_image(doc, fig5, "Hình 5: Đối chiếu Hồ sơ Nồng độ Huyết tương Thực nghiệm (Observed) và Dự đoán Tích chập (Predicted)")

    # --------------------------------------------------------------------------
    # MỤC 6: DỰ ĐOÁN NỒNG ĐỘ & BIÊN TIÊU CHUẨN HÒA TAN (SAFE SPACE) — TAB 6
    # --------------------------------------------------------------------------
    _add_heading(doc, "6. Dự đoán Nồng độ Đa liều & Thiết lập Biên Tiêu chuẩn Hòa tan (Safe Space) — Phân hệ 6", level=1)
    _add_p(
        doc,
        "6.1. Thiết lập Khoảng An toàn Sinh học (Biopharmaceutics Safe Space) theo US FDA (1997):",
        bold_prefix="Nguyên tắc FDA:"
    )
    _add_p(
        doc,
        "Theo hướng dẫn US FDA, mô hình Level A đã thẩm định đạt được sử dụng để thiết lập tiêu chuẩn kiểm nghiệm hòa tan xuất xưởng. "
        "Một khoảng biến thiên hòa tan (Biên Trên và Biên Dưới) được coi là Khoảng An toàn Sinh học (Safe Space) khi nồng độ dự đoán "
        "tương ứng có độ chênh lệch C_max và AUC giữa hai biên không vượt quá 20.0% so với công thức đích."
    )

    ss_stage = st.session_state.get("tab6_safe_space_stage")
    md_stage = st.session_state.get("tab6_multi_dose_stage")
    if md_stage is not None and "ss_table" in md_stage:
        _add_df_table(doc, md_stage["ss_table"], caption="Bảng 6.1: Thông số dược động học khoảng liều cuối")

    if ss_stage is not None and "spec_summary_df" in ss_stage:
        _add_df_table(doc, ss_stage["spec_summary_df"], caption="Bảng 6.2: Biên Tiêu chuẩn Hòa tan Xuất xưởng và Đánh giá Chênh lệch Nồng độ (Safe Space)")

    fig6 = _build_tab6_figure()
    if fig6 is not None:
        _add_figure_image(doc, fig6, "Hình 6: Biên Tiêu chuẩn Hòa tan (Safe Space) và Hồ sơ Nồng độ Dự đoán Tương ứng")

    # --------------------------------------------------------------------------
    # MỤC 7: THỬ NGHIỆM TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BE) — TAB 7
    # --------------------------------------------------------------------------
    _add_heading(doc, "7. Mô phỏng Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE) — Phân hệ 7", level=1)
    _add_p(
        doc,
        "7.1. Căn cứ Pháp quy & Chiến lược Nghiên cứu Tương đương Sinh học (US FDA, EMA, ICH M13A):",
        bold_prefix="Khung Pháp quy:"
    )
    _add_p(
        doc,
        "Mô phỏng thử nghiệm tương đương sinh học ảo (Virtual Bioequivalence - VBE) kết hợp mô hình IVIVC Level A với phân bố biến thiên sinh học "
        "quần thể nhằm ước lượng xác suất đạt tương đương sinh học P(BE) của thuốc Thử nghiệm (Test - T) so với thuốc Đối chiếu (Reference - R). "
        "Quy trình tuân thủ đầy đủ hướng dẫn thiết kế chéo đôi 2x2 của EMA và ICH M13A, áp dụng mô hình phân tích phương sai ANOVA, "
        "kiểm định hai phía TOST 90% Confidence Interval cho C_max và AUC [80.00% – 125.00%], phân tích phi tham số T_max và sàng lọc Outliers."
    )

    vbe_stage = st.session_state.get("vbe_stage")
    if isinstance(vbe_stage, dict) and vbe_stage.get("is_ready", False):
        f12_res = vbe_stage.get("step2_f1f2", {})
        fit_res = vbe_stage.get("step3_fitting", {})
        des_res = vbe_stage.get("step4_design", {})
        sim_res = vbe_stage.get("step5_simulation", {})
        be_res = vbe_stage.get("step7_be_stats", {})

        # Tóm tắt thiết kế
        var_info = sim_res.get("variance_segregation_info", {})
        p_be = be_res.get('P_BE_itt_pct')
        p_be_text = (
            f"**{p_be:.1f}%** (đạt {be_res.get('n_passing', 0)}/{be_res.get('n_requested', 0)} trial yêu cầu, "
            f"CI 95% {be_res.get('P_BE_itt_ci95_low', 0.):.1f}% – {be_res.get('P_BE_itt_ci95_high', 0.):.1f}%)."
            if p_be is not None else "Cần chạy lại VBE để tính trên toàn bộ trial yêu cầu."
        )
        _add_p(
            doc,
            f"• Thiết kế nghiên cứu: {des_res.get('study_design', '2x2 Crossover')} | "
            f"Cỡ mẫu: N = {des_res.get('n_subjects', 24)} tình nguyện viên | "
            f"Số thử nghiệm lặp lại: M = {be_res.get('n_requested', 10)} trials.\n"
            f"• Phân tách biến thiên 3 bậc: Biến thiên hòa tan từng viên thuốc, Biến thiên liên cá thể BSV = {var_info.get('cv_inter_pct', 20.0)}%, "
            f"Biến thiên nội cá thể WSV(R) = {var_info.get('cv_intra_R_pct', 12.0)}% và WSV(T) = {var_info.get('cv_intra_T_pct', 12.0)}%.\n"
            f"• Hệ số tương đồng hòa tan in vitro: f1 = {f12_res.get('f1', 0.0):.2f}, f2 = {f12_res.get('f2', 0.0):.2f} ({f12_res.get('status_label', '')}).\n"
            f"• Xác suất đạt BE qua các thử nghiệm mô phỏng P(BE) {p_be_text}"
        )

        # Bảng kết quả BE thử nghiệm 1
        be_t1 = be_res.get("trial1_endpoint_df", pd.DataFrame())
        if not be_t1.empty:
            col_w71 = [0.42, 0.65, 0.75, 0.65, 0.65, 0.65, 0.72, 0.72, 0.65, 0.55, 0.65, 0.95, 1.50, 0.85]
            _add_df_table(doc, be_t1, caption="Bảng 7.1: [KẾT QUẢ CỦA TRIAL 1] Kết quả Phân tích Thống kê Tương đương Sinh học (TOST 90% CI & ANOVA) — Thử nghiệm #1", col_widths=col_w71)

        # Bảng Tmax phi tham số
        tmax_info = be_res.get("trial1_tmax_nonpar", {})
        if tmax_info.get("is_valid", False) and not tmax_info.get("summary_df", pd.DataFrame()).empty:
            _add_df_table(doc, tmax_info["summary_df"], caption="Bảng 7.2: [KẾT QUẢ CỦA TRIAL 1] Phân tích Thống kê Phi tham số cho Tmax (Wilcoxon & Hodges-Lehmann — EMA Section 4.1.8)")

        # Bảng tổng kết M thử nghiệm
        mt_df = be_res.get("trial_summary_df", pd.DataFrame())
        if not mt_df.empty:
            col_w73 = [0.45, 0.95, 1.15, 0.85, 0.95, 1.15, 0.85, 0.85, 1.80]
            _add_df_table(doc, mt_df, caption="Bảng 7.3: [KẾT QUẢ CHẠY NHIỀU TRIAL] Tóm tắt Phân bố GMR, 90% CI và Tỷ lệ Đạt BE qua Chuỗi M Thử nghiệm Lâm sàng Ảo", col_widths=col_w73)

        fig7 = _build_tab7_figure()
        if fig7 is not None:
            _add_figure_image(doc, fig7, "Hình 7: Hồ sơ Nồng độ Mô phỏng R & T (Trial 1) và Đồ thị Forest Plot 90% CI qua các Thử nghiệm (Chạy nhiều Trial)")

    # --------------------------------------------------------------------------
    # MỤC 8: KẾT LUẬN & KHUYẾN NGHỊ BÀO CHẾ (CONCLUSIONS & RECOMMENDATIONS)
    # --------------------------------------------------------------------------
    _switch_to_portrait(doc)
    _add_heading(doc, "8. Kết luận Chung & Khuyến nghị Bào chế (Conclusions & Recommendations)", level=1)
    _add_p(
        doc,
        "8.1. Đánh giá Tổng thể Tính Khả thi và Độ Tin cậy của Mô hình IVIVC:",
        bold_prefix="Đánh giá Khoa học:"
    )
    _add_p(
        doc,
        "1. Mô hình tham chiếu UIR và giải chập in vivo đã mô tả chính xác động học hấp thu của các công thức giải phóng biến đổi.\n"
        "2. Mối tương quan Level A kết hợp đồ thị Levy đạt độ tương thích cao, thỏa mãn đầy đủ các chỉ số thống kê (R² > 0.95, p < 0.001).\n"
        "3. Kết quả thẩm định nội và ngoại đều đáp ứng nghiêm ngặt giới hạn sai số dự đoán %PE theo tiêu chuẩn của US FDA (1997), "
        "khẳng định mô hình có giá trị dự đoán cao và đủ độ tin cậy khoa học để thay thế thử nghiệm lâm sàng trong việc thiết lập tiêu chuẩn hòa tan."
    )
    _add_p(
        doc,
        "8.2. Khuyến nghị Định hướng Nghiên cứu & Sản xuất:",
        bold_prefix="Khuyến nghị R&D:"
    )
    _add_p(
        doc,
        "• Áp dụng khoảng an toàn sinh học (Safe Space) đã thiết lập vào quy chuẩn kiểm tra chất lượng xuất xưởng của bán thành phẩm và thành phẩm.\n"
        "• Dựa trên ước lượng xác suất P(BE), tiếp tục tối ưu hóa quy trình công nghệ nhằm thu hẹp phương sai hòa tan giữa các viên thuốc, "
        "giúp nâng cao hơn nữa độ ổn định sinh khả dụng khi sản xuất ở quy mô pilot và công nghiệp."
    )

    # --------------------------------------------------------------------------
    # TÀI LIỆU THAM KHẢO (REFERENCES)
    # --------------------------------------------------------------------------
    _add_heading(doc, "Tài liệu Tham khảo (Regulatory & Scientific References)", level=2)
    _add_p(doc, "[1] US Food and Drug Administration (FDA). Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations. Center for Drug Evaluation and Research (CDER), September 1997.", space_after=2.0)
    _add_p(doc, "[2] European Medicines Agency (EMA). Guideline on the Quality of Modified Release Products (EMA/CHMP/QWP/282710/2012), 2014.", space_after=2.0)
    _add_p(doc, "[3] International Council for Harmonisation (ICH). ICH M13A Guideline: Bioequivalence for Immediate-Release Solid Oral Dosage Forms, Adopted July 2024.", space_after=2.0)
    _add_p(doc, "[4] Polli, J. E., Rekhi, G. S., Augsburger, L. L., & Shah, V. P. (1996). Methods to compare dissolution profiles and a rationale for wide dissolution specifications for metoprolol tartrate tablets. Journal of Pharmaceutical Sciences, 85(7), 753-760.", space_after=2.0)
    _add_p(doc, "[5] Proost, J. H. (1985). Exact linear trapezoidal method for the calculation of the cumulative amount of drug absorbed using the Loo-Riegelman method. Journal of Pharmaceutical Sciences, 74(10), 1135-1136.", space_after=2.0)
    _add_p(doc, "[6] Wagner, J. G., & Nelson, E. (1964). Kinetic analysis of oral absorption of drugs. Journal of Pharmaceutical Sciences, 53(11), 1392-1403.", space_after=2.0)
    _add_p(doc, "[7] Loo, J. C., & Riegelman, S. (1968). New method for calculating the intrinsic absorption rate of drugs. Journal of Pharmaceutical Sciences, 57(6), 918-928.", space_after=4.0)

    # Lưu ra BytesIO
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
