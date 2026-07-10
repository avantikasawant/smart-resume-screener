"""Extracts raw text from an uploaded resume (PDF or .txt)."""
import io

from fastapi import UploadFile, HTTPException
from pypdf import PdfReader


async def extract_text(file: UploadFile) -> str:
    raw = await file.read()
    name = (file.filename or "").lower()

    if name.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(raw))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:
            raise HTTPException(400, f"Could not read PDF '{file.filename}': {exc}")
    elif name.endswith(".txt"):
        text = raw.decode("utf-8", errors="ignore")
    else:
        raise HTTPException(400, f"Unsupported file type for '{file.filename}'. Use .pdf or .txt")

    text = text.strip()
    if not text:
        raise HTTPException(400, f"No extractable text found in '{file.filename}'")
    return text
