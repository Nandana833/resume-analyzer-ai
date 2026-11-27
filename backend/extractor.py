from pypdf import PdfReader
from docx import Document


def extract_text_from_pdf(file_path):
    reader = PdfReader(file_path)
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text)
    return "\n".join(pages)


def extract_text_from_docx(file_path):
    doc = Document(file_path)
    parts = [p.text for p in doc.paragraphs if p.text.strip()]

    # Many resumes keep content inside tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text)
    return "\n".join(parts)


def extract_text(file_path):
    path = file_path.lower()
    if path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    elif path.endswith(".docx"):
        return extract_text_from_docx(file_path)
    else:
        raise ValueError("Only PDF and DOCX files are supported")