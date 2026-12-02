"""Render the shared scientific report as a native Word document."""

from html import unescape
from io import BytesIO

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image

from components.report_layout import (
    FIGURE_MAX_HEIGHT_MM, FIGURE_WIDTH_MM, MARGINS_MM, PAGE_MM, TITLE,
    cell_text, plain_text, print_figures, report_blocks, table_columns, table_panels, text_parts,
)


FONT = "Times New Roman"


def _set_style_font(style):
    style.font.name = FONT
    properties = style.element.get_or_add_rPr().rFonts
    for attribute in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        properties.attrib.pop(qn(f"w:{attribute}"), None)
    properties.set(qn("w:eastAsia"), FONT)
    properties.set(qn("w:cs"), FONT)


def _configure_styles(doc):
    normal = doc.styles["Normal"]
    _set_style_font(normal)
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    title = doc.styles["Title"]
    _set_style_font(title)
    title.font.size = Pt(20)
    title.font.bold = True
    title.font.color.rgb = RGBColor(0, 0, 0)
    title.paragraph_format.keep_with_next = True
    for border in title.element.xpath("./w:pPr/w:pBdr"):
        border.getparent().remove(border)
    for level, size in enumerate((15, 12, 11, 11), start=1):
        style = doc.styles[f"Heading {level}"]
        _set_style_font(style)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(12 if level == 1 else 8)
        style.paragraph_format.space_after = Pt(4)
    caption = doc.styles["Caption"]
    _set_style_font(caption)
    caption.font.size = Pt(10)
    caption.font.color.rgb = RGBColor(0, 0, 0)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    caption.paragraph_format.space_before = Pt(5)
    caption.paragraph_format.space_after = Pt(6)


def _add_runs(paragraph, value):
    formats = {"sub": "subscript", "sup": "superscript", "b": "bold", "i": "italic"}
    active = set()
    for part in text_parts(value):
        tag = part.strip("<>").lower()
        if tag.lstrip("/") in formats and part.startswith("<"):
            if tag.startswith("/"):
                active.discard(tag[1:])
            else:
                active.add(tag)
        elif part.lower() in ("<br>", "<br/>", "<br />"):
            paragraph.add_run().add_break()
        elif part:
            run = paragraph.add_run(unescape(part))
            for name in active:
                setattr(run.font, formats[name], True)


def _add_table(doc, frame, caption):
    for panel, suffix in table_panels(frame):
        cap = doc.add_paragraph(style="Caption")
        cap.paragraph_format.keep_with_next = True
        _add_runs(cap, caption + suffix)
        headings, numeric, widths = table_columns(panel)
        table = doc.add_table(rows=1, cols=len(headings))
        table.style = "Table Grid"
        table.autofit = False
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            border = OxmlElement(f"w:{edge}")
            border.set(qn("w:val"), "single")
            border.set(qn("w:sz"), "4")
            border.set(qn("w:color"), "D9D9D9")
            borders.append(border)
        table._tbl.tblPr.insert_element_before(borders, "w:tblLayout", "w:tblLook")
        for column, width in zip(table.columns, widths):
            column.width = Mm(FIGURE_WIDTH_MM * width)
        row = table.rows[0]
        row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        _fill_row(row, headings, widths, numeric, True)
        for values in panel.itertuples(index=False, name=None):
            _fill_row(table.add_row(), values, widths, numeric, False)


def _fill_row(row, values, widths, numeric, header):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    for cell, value, width, is_number in zip(row.cells, values, widths, numeric):
        cell.width = Mm(FIGURE_WIDTH_MM * width)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.space_before = Pt(2)
        paragraph.paragraph_format.line_spacing = 1.05
        paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_number and not header else WD_ALIGN_PARAGRAPH.LEFT
        if header:
            paragraph.paragraph_format.keep_with_next = True
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), "EEF1F4")
            cell._tc.get_or_add_tcPr().append(shade)
        _add_runs(paragraph, cell_text(value))
        for run in paragraph.runs:
            run.font.size = Pt(9)
            if header:
                run.bold = True


def _add_figure(doc, caption, image_bytes):
    png = BytesIO(image_bytes)
    with Image.open(png) as image:
        width, height = image.size
    png.seek(0)
    drawing_width = min(FIGURE_WIDTH_MM, FIGURE_MAX_HEIGHT_MM * width / height)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    figure = paragraph.add_run().add_picture(png, width=Mm(drawing_width))
    figure._inline.docPr.set("descr", plain_text(caption))
    _add_runs(doc.add_paragraph(style="Caption"), caption)


def generate_word_report_bytes() -> bytes:
    doc = Document()
    doc.core_properties.title = TITLE
    section = doc.sections[0]
    section.page_width, section.page_height = map(Mm, PAGE_MM)
    section.left_margin, section.right_margin, section.top_margin, section.bottom_margin = map(Mm, MARGINS_MM)
    _configure_styles(doc)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)

    blocks = list(report_blocks())
    figures = print_figures(blocks)
    for block in blocks:
        if block.kind == "title":
            doc.add_paragraph(block.title, style="Title")
        elif block.kind == "heading":
            doc.add_heading(block.title, level=block.value)
        elif block.kind == "text":
            for line in block.title.splitlines():
                paragraph = doc.add_paragraph()
                paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if len(line) >= 80 else WD_ALIGN_PARAGRAPH.LEFT
                _add_runs(paragraph, line)
        elif block.kind == "table":
            _add_table(doc, block.value, block.title)
        elif block.kind == "figure":
            _add_figure(doc, block.title, figures[block.title])
    output = BytesIO()
    doc.save(output)
    return output.getvalue()
