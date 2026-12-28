import asyncio
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from xml.etree.ElementTree import ParseError

import pytest
from httpx import ASGITransport, AsyncClient
from pypdf import PdfWriter
from pypdf.actions import JavaScript
from resume_samples import sample_docx, sample_pdf

from app.documents.parse import extract
from app.documents.schemas import MAX_BYTES, Corrections, Extraction
from app.documents.service import DocumentError, classify
from app.exports.schemas import JobRef
from app.main import create_app


def test_pdf_and_scan():
    result = extract(sample_pdf())
    assert [(s.heading, s.text) for s in result.sections] == [
        ("Skills", "Python and SQL"),
        ("Projects", "Campus planner"),
    ]
    assert extract(sample_pdf([])).warnings == ["no_text"]


def test_offsets_and_warnings():
    lines = ["🎓 Student", "Skills", "", "Skills", "  SQL  "]
    result = extract(sample_docx(lines))
    assert result.warnings == ["empty_section", "duplicate_heading"]
    for s in result.sections:
        assert "\n".join(lines)[slice(*s.span)] == s.text
    assert result.sections[-1].text == "SQL"
    assert extract(sample_docx(["Campus planner"])).warnings == ["missing_headings"]


@pytest.mark.parametrize(
    "extra",
    [
        ("word/vbaProject.bin", "no"),
        ("../outside.xml", "<x/>"),
        ("word/settings.xml", "<!DOCTYPE x><x/>"),
        (
            "word/_rels/document.xml.rels",
            '<Relationships><Relationship TargetMode="External" Target="https://example.com"/></Relationships>',
        ),
        ("word/media/nested.jpg", sample_docx()),
        ("word/media/large.png", b"x" * 100000),
        ("word/embeddings/object.xml", "<a/>"),
        ("word/settings.xml", "<x>"),
    ],
)
def test_reject_archive(extra):
    with pytest.raises((ValueError, ParseError)):
        extract(sample_docx(extra=extra))


@pytest.mark.parametrize("kind", ["encrypted", "script", "pages"])
def test_reject_pdf(kind):
    out = BytesIO()
    pdf = PdfWriter()
    for _ in range(26 if kind == "pages" else 1):
        pdf.add_blank_page(width=100, height=100)
    if kind == "encrypted":
        pdf.encrypt("synthetic")
    if kind == "script":
        pdf.add_open_action(JavaScript("void(0)"))
    pdf.write(out)
    with pytest.raises(ValueError):
        extract(out.getvalue())


def test_limits_and_invalid_replies():
    full = b"%PDF-" + b"x" * (MAX_BYTES - 5)
    assert classify("test.PDF", "application/pdf", full) == "pdf"
    with pytest.raises(DocumentError):
        classify("test.pdf", None, full + b"x")
    with pytest.raises(ValueError):
        Extraction(sections=[dict(heading="Skills", text="SQL", span=(0, 1))], warnings=[])
    with pytest.raises(ValueError):
        Corrections(revision=1, corrections=["\x00"])


def test_upload_transport():
    app = create_app()
    origin = "http://127.0.0.1:3210"
    app.state.registration_origins = {origin}
    app.state.session_service = MagicMock()
    service = app.state.documents = AsyncMock()
    job = JobRef(id=uuid4(), status="queued", expires_at=None)
    service.submit.return_value = job

    async def run():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test/api/v1/"
        ) as client:
            headers = {
                "origin": origin,
                "authorization": "Bearer test",
                "idempotency-key": str(uuid4()),
            }
            for status, name, data, change, fields in [
                (403, "private.pdf", sample_pdf(), {"origin": "null"}, {}),
                (401, "private.pdf", sample_pdf(), {"authorization": ""}, {}),
                (422, "private.pdf", sample_pdf(), {"idempotency-key": "short"}, {}),
                (422, "private.pdf", sample_pdf(), {}, {"kind": "job"}),
                (400, "private.pdf", sample_pdf(), {}, {"owner": "forged"}),
                (415, "private.docx", sample_pdf(), {}, {}),
                (415, "private.pdf", b"bad", {}, {}),
                (413, "private.pdf", b"x" * (MAX_BYTES + 1), {}, {}),
                (413, "private.pdf", sample_pdf(), {"content-length": "9999999"}, {}),
                (202, "private.pdf", sample_pdf(), {}, {}),
            ]:
                res = await client.post(
                    "documents",
                    headers={**headers, **change},
                    data={"kind": "resume", **fields},
                    files={"file": (name, data, "application/octet-stream")},
                )
                assert res.status_code == status, res.text
                assert "private" not in res.text and res.headers["cache-control"] == "no-store"
            assert res.headers["location"].endswith(str(job.id))
            service.submit.assert_awaited_once()

    asyncio.run(run())
