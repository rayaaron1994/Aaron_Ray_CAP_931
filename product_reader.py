from io import BytesIO
from pathlib import Path

from docx import Document
from pptx import Presentation
from pypdf import PdfReader


def read_product_file(uploaded_file):
    """Return the readable text from an uploaded product sheet or deck."""
    extension = Path(uploaded_file.name).suffix.lower()
    data = uploaded_file.getvalue()

    if extension == ".txt":
        return data.decode("utf-8-sig").strip()

    file = BytesIO(data)
    sections = []

    if extension == ".pdf":
        for page in PdfReader(file).pages:
            sections.append(page.extract_text() or "")

    elif extension == ".docx":
        document = Document(file)
        for paragraph in document.paragraphs:
            sections.append(paragraph.text)
        for table in document.tables:
            for row in table.rows:
                sections.append(" | ".join(cell.text for cell in row.cells))

    elif extension == ".pptx":
        presentation = Presentation(file)
        for slide in presentation.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    sections.append(shape.text)
                elif shape.has_table:
                    for row in shape.table.rows:
                        sections.append(" | ".join(cell.text for cell in row.cells))

    else:
        raise ValueError("Unsupported file type.")

    return "\n\n".join(text.strip() for text in sections if text.strip())