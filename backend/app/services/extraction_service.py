from io import BytesIO
from pathlib import Path
import fitz
from docx import Document as DocxDocument
from bs4 import BeautifulSoup

def extract_text(file_bytes: bytes, filename: str, content_type: str = "") -> str:
    ext = Path(filename).suffix.lower()

    if ext == ".pdf" or content_type == "application/pdf":
        pdf = fitz.open(stream=file_bytes, filetype="pdf")
        return "\n".join(page.get_text("text") for page in pdf).strip()

    if ext == ".docx" or "wordprocessingml" in content_type:
        doc = DocxDocument(BytesIO(file_bytes))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts).strip()

    decoded = file_bytes.decode("utf-8", errors="replace")
    if ext in {".html", ".htm"} or content_type == "text/html":
        soup = BeautifulSoup(decoded, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)

    if ext == ".txt" or content_type.startswith("text/"):
        return decoded.strip()

    raise ValueError(f"Unsupported file format: {filename}")
