"""
Text extraction utility for resumes (PDF, DOCX, TXT).

Phase 3: Resume Intelligence
Handles secure file validation, size limits, and clean text extraction.
"""

import io
import re
from typing import Tuple
from fastapi import UploadFile, HTTPException, status
from pypdf import PdfReader
from docx import Document

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def extract_text_from_pdf(content: bytes) -> str:
    """Extracts text content from PDF bytes using pypdf."""
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The uploaded PDF is password-protected and cannot be parsed.",
                )

        text_parts = []
        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

        full_text = "\n".join(text_parts).strip()
        if not full_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The PDF contains no selectable text (it may be a scanned image or empty).",
            )
        return full_text
    except HTTPException:
        raise
    except Exception:
        # Never echo parser internals (paths, library details) to the client.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to parse PDF file. The file may be corrupted or unsupported.",
        )


def extract_text_from_docx(content: bytes) -> str:
    """Extracts text content from DOCX bytes using python-docx."""
    try:
        doc = Document(io.BytesIO(content))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

        # Also extract text from any tables in the document
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())

        full_text = "\n".join(paragraphs).strip()
        if not full_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The DOCX document is empty or contains no readable text.",
            )
        return full_text
    except HTTPException:
        raise
    except Exception:
        # Never echo parser internals (paths, library details) to the client.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to parse DOCX file. The file may be corrupted or unsupported.",
        )


def extract_text_from_txt(content: bytes) -> str:
    """Extracts text content from plain text bytes with encoding fallbacks."""
    for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
        try:
            text = content.decode(encoding).strip()
            if text:
                return text
        except UnicodeDecodeError:
            continue

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unable to decode text file. Please ensure it is saved with UTF-8 encoding.",
    )


def clean_extracted_text(text: str) -> str:
    """
    Normalizes whitespace and removes unprintable control characters.

    Preserves all valid Unicode text including accented characters, Indic
    scripts (Hindi, etc.), CJK, em-dashes, and other legitimate symbols.
    Only strips genuine control characters (Unicode category Cc/Cs) that
    are not newline or tab.
    """
    import unicodedata

    # Normalise line endings first
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Replace non-breaking spaces with a regular space (preserve as space, not stripped)
    text = text.replace("\xa0", " ")

    # Replace tabs with a space (tabs inside text become spaces; structure is kept by newlines)
    text = text.replace("\t", " ")

    # Remove genuine control characters (Cc category) except for \n which we keep.
    # Also remove lone surrogates (Cs category) which are invalid in Python strings.
    cleaned_chars = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch == "\n":
            cleaned_chars.append(ch)
        elif cat in ("Cc", "Cs"):
            # Strip control/surrogate characters; replace with space to avoid merging tokens
            cleaned_chars.append(" ")
        else:
            cleaned_chars.append(ch)
    text = "".join(cleaned_chars)

    # Collapse multiple blank lines (3+ newlines → 2)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Collapse repeated horizontal spaces (but not newlines)
    text = re.sub(r"[ ]{2,}", " ", text)

    return text.strip()


async def validate_and_extract_text(file: UploadFile) -> Tuple[str, str, int]:
    """
    Validates uploaded resume file and extracts clean text.

    Returns:
        (extracted_text, file_type, file_size_bytes)
    """
    filename = file.filename or "resume.pdf"
    extension = "." + filename.split(".")[-1].lower() if "." in filename else ""

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{extension}'. Allowed formats: .pdf, .docx, .txt",
        )

    # UploadFile is already spooled by multipart parsing. Bound the additional
    # in-memory copy before inspecting or parsing the file.
    content = await file.read(MAX_FILE_SIZE + 1)
    file_size = len(content)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the 10 MB limit.",
        )

    # Reject files whose bytes do not match their claimed container type.
    # This blocks extension spoofing without trusting the client MIME type.
    if extension == ".pdf" and b"%PDF-" not in content[:1024]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is not a valid PDF document.",
        )
    if extension == ".docx" and not content.startswith(b"PK\x03\x04"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is not a valid DOCX document.",
        )

    # Extract text based on file type
    if extension == ".pdf":
        raw_text = extract_text_from_pdf(content)
        file_type = "pdf"
    elif extension == ".docx":
        raw_text = extract_text_from_docx(content)
        file_type = "docx"
    else:
        raw_text = extract_text_from_txt(content)
        file_type = "txt"

    cleaned_text = clean_extracted_text(raw_text)
    if len(cleaned_text) < 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The resume contains too little readable text to extract meaningful skills.",
        )

    return cleaned_text, file_type, file_size
