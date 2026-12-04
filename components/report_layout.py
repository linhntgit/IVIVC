"""Shared scientific report structure and print formatting."""

from collections import defaultdict
from dataclasses import dataclass
import logging
import re
from html import unescape
from numbers import Integral, Real
from pathlib import Path
from tempfile import TemporaryDirectory
import threading

import pandas as pd
import plotly.io as pio
import streamlit as st

from components.report_content import MODULES, current_report_views, module_report_items


_LOGGER = logging.getLogger(__name__)
_CHROME_INSTALL_LOCK = threading.Lock()
TITLE = "Báo cáo kết quả PK, IVIVC và VBE"
PAGE_MM = (210, 297)
MARGINS_MM = (30, 18, 22, 22)  # Left, right, top, bottom.
FIGURE_WIDTH_MM = PAGE_MM[0] - sum(MARGINS_MM[:2])
FIGURE_MAX_HEIGHT_MM = 210
FIGURE_DPI = 350
TABLE_MAX_COLUMNS = 7
_INLINE = re.compile(r"(<(?:/?(?:sub|sup|b|i)|br\s*/?)>)", re.IGNORECASE)


def text_parts(value):
    return _INLINE.split(str(value))


def plain_text(value):
    return unescape("".join(text for text in text_parts(value) if not _INLINE.fullmatch(text)))


@dataclass(frozen=True)
class Block:
    kind: str
    title: str
    value: object = None


def _metadata():
    for label, key in (
        ("Đề tài", "project_title"), ("Cơ sở đào tạo", "institution_name"),
        ("Đơn vị", "department_name"), ("Cán bộ hướng dẫn", "instructor_name"),
        ("Học viên", "student_name"), ("Mã số học viên", "student_id"),
        ("Lớp", "student_class"), ("Khóa", "student_course"),
    ):
        value = st.session_state.get(key)
        if not value:
            continue
        if key == "instructor_name" and value.strip() == "Nguyễn Trần Linh":
            value = "TS. Nguyễn Trần Linh"
        if key == "department_name" and value.strip().casefold() == "bào chế và công nghệ dược phẩm":
            value = "Khoa Bào chế và Công nghệ dược phẩm"
        yield label, value


def report_blocks():
    yield Block("title", TITLE)
    for label, value in _metadata():
        yield Block("text", f"{label} – {value}")
    yield Block("heading", "Phạm vi và cách đọc báo cáo", 1)
    yield Block("text", "Nguồn dữ liệu là bảng đầu vào và kết quả tính của dự án hiện hành. "
                "Các bảng và hình kết quả phản ánh lựa chọn hiển thị gần nhất tại từng phân hệ. "
                "Dấu — biểu thị ô thiếu giá trị. Số thực chưa định dạng được trình bày tối đa tám chữ số có nghĩa.")
    units = " · ".join(
        f"{name} {st.session_state[key]}" for name, key in
        (("liều", "dose_unit"), ("nồng độ", "conc_unit"), ("thời gian", "time_unit"))
        if st.session_state.get(key)
    )
    if units:
        yield Block("text", f"Đơn vị khai báo cho dữ liệu tham chiếu tĩnh mạch – {units}.")
    views = current_report_views()
    for number, (name, _) in enumerate(MODULES, start=1):
        yield Block("heading", f"{number}. {name}", 1)
        items = module_report_items(number, views)
        if number not in views:
            yield Block("text", "[CẦN BỔ SUNG DỮ LIỆU] Chưa ghi nhận giao diện kết quả cho dữ liệu hiện tại. "
                        "Mở phân hệ này trong ứng dụng để bổ sung bảng và hình theo giao diện.")
        elif not any(item.kind in ("figure", "table") and item.section != "Dữ liệu đầu vào" for item in items):
            yield Block("text", "[CẦN BỔ SUNG DỮ LIỆU] Chưa có bảng hoặc hình kết quả ở phân hệ này.")

        sections = defaultdict(list)
        for item in items:
            sections[item.section].append(item)
        counters = defaultdict(int)
        for section_number, (section, entries) in enumerate(sections.items(), start=1):
            yield Block("heading", f"{number}.{section_number}. {section}", 2)
            for item in entries:
                if item.kind == "text":
                    yield Block(item.kind, item.title)
                    continue
                counters[item.kind] += 1
                label = "Bảng" if item.kind == "table" else "Hình"
                caption = f"{label} {number}.{counters[item.kind]}. {item.title}"
                yield Block(item.kind, caption, item.data)


def cell_text(value):
    if pd.isna(value):
        return "—"
    if isinstance(value, bool):
        return "Có" if value else "Không"
    if isinstance(value, Integral):
        return str(value)
    if isinstance(value, Real):
        return f"{value:.8g}"
    return str(value)


def table_panels(frame):
    """Keep a shared identifier next to every group of columns in wide tables."""
    if len(frame.columns) <= TABLE_MAX_COLUMNS:
        yield frame, ""
        return
    step = TABLE_MAX_COLUMNS - 1
    for start in range(1, len(frame.columns), step):
        stop = min(start + step, len(frame.columns))
        panel = (start - 1) // step + 1
        yield frame.iloc[:, [0, *range(start, stop)]], f" (phần {panel}, cột {start + 1}–{stop})"


def table_columns(frame):
    headings = [str(column) for column in frame.columns]
    numeric = [pd.api.types.is_numeric_dtype(dtype) for dtype in frame.dtypes]
    minimums, weights = [], []
    for index, (heading, is_numeric) in enumerate(zip(headings, numeric)):
        sample = frame.iloc[:100, index].map(cell_text)
        typical = sample.str.len().quantile(0.8) if not sample.empty else 0
        if is_numeric:
            max_chars = sample.str.len().max() if not sample.empty else 0
            minimums.append(max(36, min(65, 10 + 4.5 * max_chars)))
        else:
            minimums.append(44)
        weights.append(max(9, min(18 if is_numeric else 42, max(typical, 0.6 * len(plain_text(heading))))))
    page_points = FIGURE_WIDTH_MM * 72 / 25.4
    free = max(0, page_points - sum(minimums))
    total_weight = sum(weights)
    widths = [minimum + free * weight / total_weight for minimum, weight in zip(minimums, weights)]
    total_width = sum(widths)
    return headings, numeric, [width / total_width for width in widths]


def _wrap_subplot_titles(figure):
    axes = [axis for axis in figure.select_xaxes() if axis.domain]
    if not axes:
        return
    plot_width = figure.layout.width - (figure.layout.margin.l or 0) - (figure.layout.margin.r or 0)
    top_margin = figure.layout.margin.t or 0
    for annotation in figure.layout.annotations:
        if (annotation.xref, annotation.yref, annotation.yanchor) != ("paper", "paper", "bottom"):
            continue
        if annotation.x is None or annotation.y is None or not annotation.text:
            continue
        axis = next((axis for axis in axes if abs(sum(axis.domain) / 2 - annotation.x) < 0.001), None)
        if axis is None:
            continue
        font_size = annotation.font.size or 12
        char_limit = max(12, int(plot_width * (axis.domain[1] - axis.domain[0]) / (font_size * 0.58)))
        lines = [""]
        # Plotly's inline subscript and superscript tags remain attached to their labels.
        for word in annotation.text.split():
            combined = f"{lines[-1]} {word}".strip()
            if lines[-1] and len(plain_text(combined)) > char_limit:
                lines.append(word)
            else:
                lines[-1] = combined
        if len(lines) > 1:
            annotation.text = "<br>".join(lines)
            if annotation.y >= 0.99:
                top_margin = max(top_margin, 14 + int(font_size * 1.25 * len(lines)))
    if top_margin > (figure.layout.margin.t or 0):
        figure.update_layout(margin_t=top_margin)


def _is_missing_browser_error(exc: BaseException) -> bool:
    """Detect Kaleido/Choreographer missing-browser errors along the exception chain."""
    seen: set[int] = set()
    pending: list[BaseException | None] = [exc]
    markers = ("requires google chrome", "browser not found", "plotly_get_chrome", "kaleido_get_chrome")
    while pending:
        current = pending.pop()
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        if type(current).__name__ == "ChromeNotFoundError":
            return True
        message = str(current).lower()
        if any(marker in message for marker in markers):
            return True
        pending.extend((current.__cause__, current.__context__))
    return False


def _download_kaleido_chrome() -> None:
    """Download Choreographer's managed Chrome binary once when no browser is installed."""
    with _CHROME_INSTALL_LOCK:
        import kaleido

        _LOGGER.info("No system Chrome/Chromium found; downloading Chrome for Kaleido.")
        kaleido.get_chrome_sync()


def _error_summary(exc: BaseException) -> str:
    """Return a concise single-line summary of an exception for UI display."""
    first_line = next((line.strip() for line in str(exc).splitlines() if line.strip()), "")
    text = f"{type(exc).__name__}: {first_line}" if first_line else type(exc).__name__
    if len(text) <= 180:
        return text
    return f"{text[:177]}..."


def print_figures(blocks):
    """Render all figures in one Kaleido session at the report's physical resolution."""
    charts = [block for block in blocks if block.kind == "figure"]
    if not charts:
        return {}
    figures = []
    for block in charts:
        try:
            figure = pio.from_json(block.value)
            width = figure.layout.width or 760
            height = figure.layout.height or 420
            figure.update_layout(width=width, height=height, paper_bgcolor="white", plot_bgcolor="white")
            _wrap_subplot_titles(figure)
            figures.append(figure)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"Dữ liệu đồ thị không hợp lệ cho {block.title}.") from exc

    scales = [FIGURE_DPI * FIGURE_WIDTH_MM / (25.4 * fig.layout.width) for fig in figures]
    try:
        with TemporaryDirectory(prefix="ivivc-report-") as directory:
            paths = [Path(directory) / f"{index}.png" for index in range(len(figures))]
            try:
                pio.write_images(fig=figures, file=paths, scale=scales)
            except Exception as first_exc:
                if not _is_missing_browser_error(first_exc):
                    raise
                _download_kaleido_chrome()
                pio.write_images(fig=figures, file=paths, scale=scales)
            return {block.title: path.read_bytes() for block, path in zip(charts, paths)}
    except Exception as exc:
        _LOGGER.exception("Failed to render report figures with Kaleido")
        raise RuntimeError(
            "Không thể kết xuất đồ thị. Kiểm tra cài đặt Kaleido và Chrome/Chromium. "
            f"({_error_summary(exc)})"
        ) from exc
