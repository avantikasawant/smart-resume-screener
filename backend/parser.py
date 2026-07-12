"""
parser.py
Extracts raw text from an uploaded resume file (PDF or plain text).
Structured field extraction (skills / experience / education) is delegated
to the LLM in matcher.py, since that generalises far better across resume
formats than brittle regex rules.
"""

import io
import pdfplumber


def extract_text_from_upload(filename: str, file_bytes: bytes) -> str:
    """Return plain text content from an uploaded resume file."""
    lower = filename.lower()

    if lower.endswith(".pdf"):
        return _extract_pdf_text(file_bytes)
    elif lower.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore")
    else:
        # Best-effort fallback: try to decode as text
        try:
            return file_bytes.decode("utf-8", errors="ignore")
        except Exception:
            raise ValueError(f"Unsupported file type for '{filename}'. Please upload a .pdf or .txt resume.")


def _extract_pdf_text(file_bytes: bytes) -> str:
    text_chunks = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_chunks.append(page_text)
    text = "\n".join(text_chunks).strip()
    if not text:
        raise ValueError("Could not extract any text from this PDF. It may be a scanned image without OCR.")
    return text
