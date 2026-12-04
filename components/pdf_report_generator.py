"""Create a paginated PDF with a hierarchical outline and selectable tables."""

from functools import lru_cache
from html import escape, unescape
from io import BytesIO
import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, LongTable, Paragraph, SimpleDocTemplate, TableStyle

from components.report_layout import (
    FIGURE_MAX_HEIGHT_MM, FIGURE_WIDTH_MM, MARGINS_MM, PAGE_MM, TITLE,
    cell_text, print_figures, report_blocks, table_columns, table_panels, text_parts,
)


FONT = "ReportSerif"
_STYLE = {
    "title": dict(fontName=f"{FONT}-Bold", fontSize=20, leading=24, keepWithNext=True, spaceAfter=8),
    "heading1": dict(fontName=f"{FONT}-Bold", fontSize=15, leading=18, spaceBefore=12, spaceAfter=4, keepWithNext=True),
    "heading2": dict(fontName=f"{FONT}-Bold", fontSize=12, leading=15, spaceBefore=8, spaceAfter=4, keepWithNext=True),
    "text": dict(fontSize=11, leading=13.5, spaceAfter=6),
    "long_text": dict(fontSize=11, leading=13.5, alignment=TA_JUSTIFY, spaceAfter=6),
    "caption": dict(fontSize=10, leading=12.5, spaceBefore=5, spaceAfter=6),
    "cell": dict(fontSize=9, leading=11),
    "number": dict(fontSize=9, leading=11, alignment=TA_RIGHT),
    "header": dict(fontName=f"{FONT}-Bold", fontSize=9, leading=11),
}


@lru_cache(maxsize=1)
def _register_pdf_fonts():
    from matplotlib import get_data_path

    fonts = (
        (Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
         ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")),
        (Path("/usr/share/fonts/truetype/liberation2"),
         tuple(f"LiberationSerif-{weight}.ttf" for weight in ("Regular", "Bold", "Italic", "BoldItalic"))),
        (Path("/usr/share/fonts/truetype/liberation"),
         tuple(f"LiberationSerif-{weight}.ttf" for weight in ("Regular", "Bold", "Italic", "BoldItalic"))),
        (Path(get_data_path()) / "fonts" / "ttf",
         ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf", "DejaVuSerif-BoldItalic.ttf")),
    )
    for folder, names in fonts:
        if all((folder / name).is_file() for name in names):
            font_names = (FONT, f"{FONT}-Bold", f"{FONT}-Italic", f"{FONT}-BoldItalic")
            for font_name, name in zip(font_names, names):
                pdfmetrics.registerFont(TTFont(font_name, str(folder / name)))
            pdfmetrics.registerFontFamily(FONT, *font_names)
            return
    raise RuntimeError("Không tìm thấy bộ phông TrueType hỗ trợ chữ tiếng Việt.")


def _pdf_text(text):
    tags = {"<sub>", "</sub>", "<sup>", "</sup>", "<b>", "</b>", "<i>", "</i>"}
    parts = []
    for part in text_parts(text):
        tag = part.lower()
        if tag in tags:
            parts.append(tag)
        elif tag in ("<br>", "<br/>", "<br />"):
            parts.append("<br/>")
        else:
            parts.append(escape(unescape(part)).replace("\n", "<br/>"))
    return "".join(parts)


def _paragraph(text, style):
    settings = {"fontName": FONT, "alignment": TA_LEFT, **_STYLE[style]}
    return Paragraph(_pdf_text(text), ParagraphStyle(style, **settings))


class _ReportPDF(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        outline = getattr(flowable, "report_outline", None)
        if outline:
            label, level, key = outline
            self.canv.bookmarkHorizontalAbsolute(key, self.frame._y + flowable.height)
            self.canv.addOutlineEntry(label, key, level=level - 1)


def _page_footer(canvas, document):
    canvas.showOutline()
    canvas.setFont(FONT, 9)
    canvas.drawRightString(document.pagesize[0] - document.rightMargin, 12 * mm, str(document.page))


def _table_flowables(frame, caption):
    for panel, suffix in table_panels(frame):
        headings, numeric, proportions = table_columns(panel)
        widths = [FIGURE_WIDTH_MM * mm * p for p in proportions]
        rows = [[_paragraph(heading, "header") for heading in headings]]
        rows.extend(
            [_paragraph(cell_text(value), "number" if is_number else "cell")
             for value, is_number in zip(values, numeric)]
            for values in panel.itertuples(index=False, name=None)
        )
        cap = _paragraph(caption + suffix, "caption")
        cap.keepWithNext = True
        yield cap
        yield LongTable(rows, colWidths=widths, repeatRows=1, splitInRow=1, hAlign="LEFT",
                        spaceAfter=6, style=TableStyle([
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF1F4")),
                            ("LINEABOVE", (0, 0), (-1, 0), 0.6, colors.HexColor("#52606D")),
                            ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#52606D")),
                            ("LINEBELOW", (0, -1), (-1, -1), 0.6, colors.HexColor("#52606D")),
                            ("LEFTPADDING", (0, 0), (-1, -1), 4),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                        ]))


def generate_pdf_report_bytes() -> bytes:
    _register_pdf_fonts()
    output = BytesIO()
    left, right, top, bottom = (margin * mm for margin in MARGINS_MM)
    document = _ReportPDF(output, pagesize=tuple(side * mm for side in PAGE_MM),
                          leftMargin=left - 6, rightMargin=right - 6, topMargin=top, bottomMargin=bottom,
                          title=TITLE)
    flowables = []
    blocks = list(report_blocks())
    figures = print_figures(blocks)
    for index, block in enumerate(blocks):
        if block.kind == "heading":
            paragraph = _paragraph(block.title, f"heading{block.value}")
            paragraph.report_outline = (block.title, block.value, f"section-{index}")
            flowables.append(paragraph)
        elif block.kind == "title":
            flowables.append(_paragraph(block.title, "title"))
        elif block.kind == "text":
            for line in block.title.splitlines():
                flowables.append(_paragraph(line, "long_text" if len(line) >= 80 else "text"))
        elif block.kind == "table":
            flowables.extend(_table_flowables(block.value, block.title))
        elif block.kind == "figure":
            figure = Image(BytesIO(figures[block.title]), width=FIGURE_WIDTH_MM * mm,
                           height=FIGURE_MAX_HEIGHT_MM * mm, kind="proportional")
            figure.keepWithNext = True
            flowables.extend((figure, _paragraph(block.title, "caption")))
    document.build(flowables, onFirstPage=_page_footer, onLaterPages=_page_footer)
    return output.getvalue()
