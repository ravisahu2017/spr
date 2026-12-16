"""Shared structured legal document content + Word (.docx) renderer using python-docx."""

from dataclasses import dataclass, field
from io import BytesIO

from docx import Document
from docx.shared import Inches, Pt, RGBColor


@dataclass
class LegalDocSectionTable:
    """Tabular section embedded inside a legal document (.docx and .pdf)."""

    title: str
    headers: list[str]
    rows: list[list[str]]


@dataclass
class LegalDocContent:
    """Normalized blueprint shared identically by .docx and .pdf generators."""

    doc_title: str
    doc_subtitle: str
    document_number: str
    version: int
    issue_date_str: str
    project_name: str
    project_code: str
    project_address: str
    recipient_heading: str
    recipient_lines: list[str] = field(default_factory=list)
    subject_line: str = ""
    particulars: list[tuple[str, str]] = field(default_factory=list)
    clauses: list[str] = field(default_factory=list)
    tables: list[LegalDocSectionTable] = field(default_factory=list)
    buyer_signatory: str = "Allottee / Buyer"
    builder_signatory: str = "Authorized Signatory, SPR Infra Homes Pvt. Ltd."


def render_legal_docx(content: LegalDocContent) -> bytes:
    """Render a structured LegalDocContent payload into a formatted .docx binary."""
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    header_p = doc.add_paragraph()
    brand_run = header_p.add_run("SPR INFRA HOMES PVT. LTD.")
    brand_run.bold = True
    brand_run.font.size = Pt(15)
    brand_run.font.color.rgb = RGBColor(0x17, 0x24, 0x3D)
    sub_run = doc.add_paragraph()
    sub_run.add_run(
        f"{content.project_name} ({content.project_code}) · {content.project_address}"
    ).font.size = Pt(9.5)

    title_p = doc.add_paragraph()
    title_run = title_p.add_run(content.doc_title.upper())
    title_run.bold = True
    title_run.font.size = Pt(13)
    title_run.font.color.rgb = RGBColor(0xC2, 0x61, 0x1C)

    meta_p = doc.add_paragraph()
    meta_p.add_run(
        f"Ref: {content.document_number} (v{content.version})   |   Date: {content.issue_date_str}"
    ).font.size = Pt(9.5)

    rec_h = doc.add_paragraph()
    rec_run = rec_h.add_run(content.recipient_heading)
    rec_run.bold = True
    rec_run.font.size = Pt(10)
    for line in content.recipient_lines:
        p = doc.add_paragraph(line)
        p.paragraph_format.space_after = Pt(2)

    if content.subject_line:
        subj = doc.add_paragraph()
        s_run = subj.add_run(f"Subject: {content.subject_line}")
        s_run.bold = True
        s_run.font.size = Pt(10.5)

    if content.particulars:
        doc.add_paragraph().add_run("Key Unit & Transaction Particulars").bold = True
        tbl = doc.add_table(rows=len(content.particulars), cols=2)
        tbl.style = "Table Grid"
        for idx, (k, v) in enumerate(content.particulars):
            tbl.cell(idx, 0).text = k
            tbl.cell(idx, 1).text = v

    if content.clauses:
        doc.add_paragraph().add_run("Terms, Covenants & Acknowledgements").bold = True
        for idx, clause in enumerate(content.clauses, start=1):
            p = doc.add_paragraph(f"{idx}. {clause}")
            p.paragraph_format.space_after = Pt(4)

    for sec_table in content.tables:
        if not sec_table.rows:
            continue
        doc.add_paragraph().add_run(sec_table.title).bold = True
        tbl = doc.add_table(rows=len(sec_table.rows) + 1, cols=len(sec_table.headers))
        tbl.style = "Table Grid"
        for c_idx, h in enumerate(sec_table.headers):
            run = tbl.cell(0, c_idx).paragraphs[0].add_run(h)
            run.bold = True
        for r_idx, row in enumerate(sec_table.rows, start=1):
            for c_idx, val in enumerate(row):
                tbl.cell(r_idx, c_idx).text = val

    doc.add_paragraph("")
    sig_tbl = doc.add_table(rows=2, cols=2)
    sig_tbl.cell(0, 0).text = "\n\n____________________________"
    sig_tbl.cell(0, 1).text = "\n\n____________________________"
    sig_tbl.cell(1, 0).text = content.buyer_signatory
    sig_tbl.cell(1, 1).text = content.builder_signatory

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
