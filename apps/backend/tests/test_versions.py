from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pypdf import PdfReader

from app.matching.schemas import MatchError
from app.tailoring.pdf import render
from app.tailoring.versions import compose


def test_classic_order_and_passive_text():
    value = "<script>literal</script> https://example.org (ongoing) — Café"
    data = render(
        "Test Student",
        [
            {"heading": "Projects", "text": value},
            {"heading": "Education", "text": "Test University"},
        ],
    )
    pdf = PdfReader(BytesIO(data))
    assert len(pdf.pages) == 1
    assert pdf.pages[0].extract_text().splitlines() == [
        "Test Student",
        "Projects",
        value,
        "Education",
        "Test University",
    ]
    assert "/Annots" not in pdf.pages[0]
    assert "/OpenAction" not in pdf.root_object


def test_wrapping():
    data = render("Student", [{"heading": "Projects", "text": "X" * 4000 + " end"}])
    pages = PdfReader(BytesIO(data)).pages
    assert len(pages) > 1
    result = "".join(p.extract_text() for p in pages)
    assert result.count("X") == 4000 and result.strip().endswith("end")


def test_missing_glyph():
    with pytest.raises(ValueError):
        render("学生", [])


def test_rejected_original_and_forgery():
    fact = str(uuid4())
    key = str(uuid4())
    change = dict(
        id=key,
        path="projects/" + fact,
        original="Original",
        proposed="Demo (ongoing) — Original",
        fact_ids=[fact],
        reason="Test",
    )
    row = SimpleNamespace(items=[], changes=[change], ranking=[], decisions={key: "reject"})
    facts = [{"id": fact, "data": {"status": "ongoing"}}]
    assert compose(row, facts, ([], [change])) == [
        {"heading": "Projects · ongoing", "text": "Original", "fact_ids": [fact]}
    ]
    with pytest.raises(MatchError):
        compose(row, facts, ([], [dict(change, original="Different")]))
    row.decisions.clear()
    with pytest.raises(MatchError):
        compose(row, facts, ([], [change]))
