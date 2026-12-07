"""Upload validation and parser-error hygiene tests."""

import pytest


def test_pdf_extension_with_non_pdf_content_is_rejected(client, make_user):
    headers, _ = make_user(email="upload_fake_pdf@example.com")
    res = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("resume.pdf", b"not a pdf", "application/pdf")},
    )
    assert res.status_code == 400
    assert "valid PDF" in res.json()["detail"]


def test_docx_extension_with_non_zip_content_is_rejected(client, make_user):
    headers, _ = make_user(email="upload_fake_docx@example.com")
    res = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("resume.docx", b"\x00\x01garbage", "application/octet-stream")},
    )
    assert res.status_code == 400
    assert "valid DOCX" in res.json()["detail"]


def test_malformed_pdf_does_not_echo_parser_internals(client, make_user):
    headers, _ = make_user(email="upload_bad_pdf@example.com")
    res = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("resume.pdf", b"%PDF-1.4\nbroken body", "application/pdf")},
    )
    assert res.status_code == 400
    detail = res.json()["detail"]
    assert "Failed to parse PDF file." in detail
    assert "Traceback" not in detail
    assert "PdfReadError" not in detail


@pytest.mark.asyncio
async def test_upload_read_is_bounded_before_size_rejection():
    from fastapi import HTTPException
    from app.services.text_extractor import MAX_FILE_SIZE, validate_and_extract_text

    class OversizedUpload:
        filename = 'resume.txt'
        requested = None

        async def read(self, size=-1):
            self.requested = size
            return b'x' * size

    upload = OversizedUpload()
    with pytest.raises(HTTPException) as exc:
        await validate_and_extract_text(upload)
    assert exc.value.status_code == 400
    assert upload.requested == MAX_FILE_SIZE + 1
