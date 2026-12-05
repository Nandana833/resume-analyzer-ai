import io
import re
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HEADING_WORDS = [
    "summary", "objective", "profile", "about me", "skills", "technical skills",
    "technologies", "experience", "work experience", "employment", "internship",
    "projects", "project", "education", "academic", "certifications",
    "certification", "achievements", "awards", "languages", "additional skills",
    "publications", "patent", "patents", "interests",
]
BULLET_RE = re.compile(r"^([•▪●◦·*–]|-\s)\s*")
DARK = RGBColor(0x1F, 0x2A, 0x44)


def is_heading(line):
    head, sep, tail = line.partition(":")
    if sep and tail.strip():          # "Additional Skills: React, SEO" is content
        return False
    s = line.strip().rstrip(":").lower()
    words = s.split()
    if not words or len(words) > 4:
        return False
    return any(s.startswith(h) for h in HEADING_WORDS)


def parse_blocks(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    blocks = []          # list of [kind, text]
    seen_heading = False
    for i, line in enumerate(lines):
        if is_heading(line):
            seen_heading = True
            blocks.append(["heading", line.rstrip(":")])
        elif not seen_heading:
            blocks.append(["name" if i == 0 else "contact", line])
        elif BULLET_RE.match(line):
            blocks.append(["bullet", BULLET_RE.sub("", line)])
        elif blocks and blocks[-1][0] in ("bullet", "text") and line[0].islower():
            blocks[-1][1] += " " + line     # a wrapped line from the PDF
        else:
            blocks.append(["text", line])
    return blocks


def add_bottom_border(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "808080")
    border.append(bottom)
    pPr.append(border)


def add_text(paragraph, text):
    # makes a short "Label:" at the start bold, e.g. "Languages: Python, JS"
    head, sep, tail = text.partition(":")
    if sep and tail.strip() and len(head.split()) <= 3:
        paragraph.add_run(head + ":").bold = True
        paragraph.add_run(" " + tail.strip())
    else:
        paragraph.add_run(text)


def build_docx(text):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = section.bottom_margin = Inches(0.7)
    section.left_margin = section.right_margin = Inches(0.8)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    for kind, content in parse_blocks(text):
        if kind == "name":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(content)
            run.bold = True
            run.font.size = Pt(20)
            run.font.color.rgb = DARK
            p.paragraph_format.space_after = Pt(2)
        elif kind == "contact":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run(content)
            p.paragraph_format.space_after = Pt(2)
        elif kind == "heading":
            p = doc.add_paragraph()
            add_bottom_border(p)          # add the border first, then spacing
            run = p.add_run(content.upper())
            run.bold = True
            run.font.size = Pt(11.5)
            run.font.color.rgb = DARK
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
        elif kind == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            add_text(p, content)
            p.paragraph_format.space_after = Pt(2)
        else:
            p = doc.add_paragraph()
            add_text(p, content)
            p.paragraph_format.space_after = Pt(4)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()