"""Build the technical manuscript DOCX from reports/report.md.

Requires the optional dependency: python -m pip install -e '.[report]'
Run from the repository root: python scripts/build_report.py
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports" / "report.md"
OUTPUT = ROOT / "reports" / "technical_report.docx"
NAVY = "17365D"
BLUE = "365F91"
LIGHT_BLUE = "D9E5F2"
PALE = "F3F6FA"
TEXT = "222222"


def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def prevent_row_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_cell_margins(cell, top=70, start=75, bottom=70, end=75) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)


def clean_math(text: str) -> str:
    text = text.replace(r"\(", "").replace(r"\)", "")
    text = text.replace(r"\Delta", "Δ").replace(r"\eta", "η")
    text = text.replace(r"\uparrow", "↑").replace(r"\downarrow", "↓")
    text = text.replace(r"\mathrm{", "").replace("}", "")
    text = text.replace(r"\,", " ").replace(r"\quad", "   ")
    text = text.replace(r"\%", "%")
    return text


def add_inline(paragraph, text: str, base_size: float = 9.5) -> None:
    """Very small Markdown inline parser: bold, italic, code, and math wrappers."""
    pattern = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")
    pos = 0
    for match in pattern.finditer(text):
        if match.start() > pos:
            run = paragraph.add_run(clean_math(text[pos:match.start()]))
            run.font.size = Pt(base_size)
            run.font.color.rgb = RGBColor.from_string(TEXT)
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(clean_math(token[2:-2]))
            run.bold = True
        elif token.startswith("`"):
            run = paragraph.add_run(clean_math(token[1:-1]))
            run.font.name = "Consolas"
            run.font.size = Pt(base_size - 0.5)
        else:
            run = paragraph.add_run(clean_math(token[1:-1]))
            run.italic = True
        if run.font.size is None:
            run.font.size = Pt(base_size)
        run.font.color.rgb = RGBColor.from_string(TEXT)
        pos = match.end()
    if pos < len(text):
        run = paragraph.add_run(clean_math(text[pos:]))
        run.font.size = Pt(base_size)
        run.font.color.rgb = RGBColor.from_string(TEXT)


def configure_document(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.72)
    section.bottom_margin = Inches(0.72)
    section.left_margin = Inches(0.82)
    section.right_margin = Inches(0.82)
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.35)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(9.5)
    normal.font.color.rgb = RGBColor.from_string(TEXT)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.08

    for name, size, color in (("Heading 1", 15, NAVY), ("Heading 2", 12, BLUE), ("Heading 3", 10.5, BLUE)):
        style = styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(10 if name != "Heading 3" else 7)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.keep_with_next = True

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = header.add_run("BWRX-300-REFERENCED LOAD-FOLLOWING DISPATCH STUDY")
    r.font.name = "Times New Roman"
    r.font.size = Pt(7.5)
    r.font.color.rgb = RGBColor.from_string("777777")

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("Dilshad Sultana  |  Version 1.2.0  |  Page ")
    r.font.name = "Times New Roman"
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor.from_string("777777")
    add_page_field(footer)


def parse_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        vals = [x.strip() for x in line.strip().strip("|").split("|")]
        if vals and all(re.fullmatch(r":?-{3,}:?", x.replace(" ", "")) for x in vals):
            continue
        rows.append(vals)
    return rows


def add_markdown_table(doc: Document, lines: list[str]) -> None:
    rows = parse_table(lines)
    if not rows:
        return
    cols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=cols)
    table.style = "Table Grid"
    table.autofit = True
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for ri, values in enumerate(rows):
        row = table.rows[ri]
        prevent_row_split(row)
        if ri == 0:
            set_repeat_table_header(row)
        for ci in range(cols):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if ri == 0:
                shade(cell, NAVY)
            elif ri % 2 == 0:
                shade(cell, PALE)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            add_inline(p, values[ci] if ci < len(values) else "", 7.4)
            for run in p.runs:
                run.font.size = Pt(7.4)
                if ri == 0:
                    run.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255)
            if ci == 0:
                p.paragraph_format.keep_together = True
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def add_paragraph(doc: Document, text: str, style=None, alignment=None, size=9.5) -> None:
    p = doc.add_paragraph(style=style)
    if alignment is not None:
        p.alignment = alignment
    p.paragraph_format.widow_control = True
    add_inline(p, text, size)
    return p


def build() -> Path:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    doc = Document()
    configure_document(doc)

    i = 0
    body_started = False
    in_references = False
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or line.strip() == "---":
            i += 1
            continue

        if line.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(18)
            p.paragraph_format.space_after = Pt(9)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(line[2:].strip())
            r.bold = True
            r.font.name = "Times New Roman"
            r.font.size = Pt(18)
            r.font.color.rgb = RGBColor.from_string(NAVY)
            body_started = True
            i += 1
            continue

        if line.startswith("**Technical manuscript draft"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(4)
            add_inline(p, line.replace("**", ""), 9)
            for r in p.runs:
                r.italic = True
                r.font.color.rgb = RGBColor.from_string("666666")
            i += 1
            continue

        if line.startswith("**Author:**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(12)
            add_inline(p, line.replace("**", ""), 10)
            i += 1
            continue

        if line.startswith("## "):
            heading_text = line[3:].strip()
            in_references = heading_text.lower() == "references"
            # Keep the short transparency statement compact at the end of the
            # manuscript rather than forcing a mostly empty final page.
            if heading_text.lower() == "ai assistance disclosure":
                p = doc.add_paragraph(heading_text, style="Heading 2")
                p.paragraph_format.space_before = Pt(5)
                p.paragraph_format.space_after = Pt(2)
            else:
                p = doc.add_paragraph(heading_text, style="Heading 1")
                if heading_text.lower() == "abstract":
                    p.paragraph_format.space_before = Pt(12)
            i += 1
            continue
        if line.startswith("### "):
            doc.add_paragraph(line[4:].strip(), style="Heading 2")
            i += 1
            continue
        if line.startswith("#### "):
            doc.add_paragraph(line[5:].strip(), style="Heading 3")
            i += 1
            continue

        if line.startswith("!["):
            m = re.match(r"!\[(.*?)\]\((.*?)\)", line)
            if m:
                caption, raw_path = m.groups()
                image_path = (SOURCE.parent / raw_path).resolve()
                if image_path.exists():
                    p = doc.add_paragraph()
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.paragraph_format.space_before = Pt(4)
                    p.paragraph_format.space_after = Pt(1)
                    p.add_run().add_picture(str(image_path), width=Inches(6.25))
                    cap = doc.add_paragraph()
                    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    cap.paragraph_format.space_after = Pt(7)
                    r = cap.add_run(caption)
                    r.italic = True
                    r.font.name = "Times New Roman"
                    r.font.size = Pt(8.5)
                    r.font.color.rgb = RGBColor.from_string("555555")
                else:
                    add_paragraph(doc, f"[Figure unavailable: {caption}]", size=8)
            i += 1
            continue

        if line.strip() == "\\[":
            expr = []
            i += 1
            while i < len(lines) and lines[i].strip() != "\\]":
                expr.append(lines[i].strip())
                i += 1
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(7)
            r = p.add_run(clean_math(" ".join(expr)))
            r.font.name = "Cambria Math"
            r.font.size = Pt(10)
            r.italic = True
            if i < len(lines):
                i += 1
            continue

        if line.startswith("```"):
            language = line[3:].strip()
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.18)
            p.paragraph_format.right_indent = Inches(0.12)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(7)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run("\n".join(code_lines))
            r.font.name = "Consolas"
            r.font.size = Pt(8)
            r.font.color.rgb = RGBColor.from_string("333333")
            ppr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:fill"), "F2F4F7")
            ppr.append(shd)
            continue

        if line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            add_markdown_table(doc, table_lines)
            continue

        if line.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.2)
            p.paragraph_format.right_indent = Inches(0.18)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(7)
            add_inline(p, line[2:], 9)
            for r in p.runs:
                r.italic = True
                r.font.color.rgb = RGBColor.from_string(BLUE)
            ppr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:fill"), LIGHT_BLUE)
            ppr.append(shd)
            i += 1
            continue

        if re.match(r"^\s*[-*] ", line):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.first_line_indent = Inches(-0.12)
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, re.sub(r"^\s*[-*] ", "", line), 9.1)
            i += 1
            continue

        if re.match(r"^\s*\d+\. ", line):
            # Preserve the Markdown list's explicit numbering instead of Word's
            # auto-numbering, which otherwise continues numbering across sections.
            match = re.match(r"^\s*(\d+)\. (.*)$", line)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.32)
            p.paragraph_format.first_line_indent = Inches(-0.25)
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, f"{match.group(1)}. {match.group(2)}", 9.1)
            i += 1
            continue

        # Merge wrapped Markdown source lines into a single Word paragraph.
        para_lines = [line.strip()]
        i += 1
        while i < len(lines):
            nxt = lines[i].rstrip()
            if (not nxt.strip() or nxt.startswith(("#", "![(", "![", "```", "|", "> "))
                    or nxt.strip() == "---" or nxt.strip() in {r"\[", r"\]"}
                    or re.match(r"^\s*[-*] ", nxt) or re.match(r"^\s*\d+\. ", nxt)):
                break
            para_lines.append(nxt.strip())
            i += 1
        text = " ".join(para_lines)
        if text.startswith("**") and text.endswith("**") and len(text) < 160:
            p = doc.add_paragraph()
            p.paragraph_format.keep_with_next = True
            add_inline(p, text, 9.5)
        else:
            p = doc.add_paragraph()
            if in_references:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.0
                add_inline(p, text, 8.7)
            else:
                add_inline(p, text, 9.5)
        body_started = True

    # Document properties are intentionally modest and identify the human author.
    doc.core_properties.title = "A transparent constraint-attribution study of load-following dispatch in a BWRX-300-referenced unit"
    doc.core_properties.subject = "Technical manuscript draft, version 1.2.0"
    doc.core_properties.author = "Dilshad Sultana"
    doc.core_properties.keywords = "SMR, BWRX-300, load following, dispatch, verification"
    doc.save(OUTPUT)
    print(f"Built {OUTPUT}")
    return OUTPUT


if __name__ == "__main__":
    build()
