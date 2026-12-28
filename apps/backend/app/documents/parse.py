"""Runs only in a disposable child of the isolated parser service."""

import logging
import re
import sys
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, is_zipfile

from defusedxml.ElementTree import fromstring
from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

from app.documents.schemas import MAX_BYTES, MAX_TEXT, Extraction, Source

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DOC_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
HEADINGS = {
    "summary",
    "professional summary",
    "objective",
    "profile",
    "education",
    "experience",
    "work experience",
    "professional experience",
    "employment",
    "projects",
    "personal projects",
    "skills",
    "technical skills",
    "certifications",
    "achievements",
    "awards",
    "languages",
    "interests",
    "publications",
    "contact",
}


def require(safe):
    if not safe:
        raise ValueError("Unsupported document")


def docx(data):
    total = 0
    seen = set()
    main = None
    with ZipFile(BytesIO(data)) as archive:
        require(len(archive.infolist()) <= 250)
        for part in archive.infolist():
            name = part.filename.lower()
            require(name not in seen and part.orig_filename == part.filename)
            seen.add(name)
            require(not re.search(r"\\|:|^/|(?:^|/)\.\.?(?:/|$)|%|vba|activex|embeddings/", name))
            require(not part.flag_bits & 1 and part.compress_type in (ZIP_STORED, ZIP_DEFLATED))
            total += part.file_size
            require(total <= 16 * 1024 * 1024 and part.file_size <= 200 * part.compress_size)
            if part.is_dir():
                continue
            require(name.endswith((".xml", ".rels", ".png", ".jpeg", ".jpg", ".gif")))
            content = archive.read(part)
            require(len(content) == part.file_size and not is_zipfile(BytesIO(content)))
            if not name.endswith((".xml", ".rels")):
                continue
            root = fromstring(content, forbid_dtd=True)
            if name == "[content_types].xml":
                require(
                    any(
                        e.get("PartName") == "/word/document.xml"
                        and e.get("ContentType") == DOC_TYPE
                        for e in root
                    )
                )
                require(all("macro" not in e.get("ContentType", "").lower() for e in root))
            if name.endswith(".rels"):
                for rel in root:
                    target = rel.get("Target", "")
                    require(
                        rel.get("TargetMode", "Internal") == "Internal"
                        and target
                        and not re.search(r"[:\\%]|^//|(?:^|/)\.\.(?:/|$)", target)
                    )
            if name == "word/document.xml":
                require(root.tag == WORD + "document")
                main = root.find(WORD + "body")
    require(main is not None and {"[content_types].xml", "_rels/.rels"} <= seen)
    return "\n".join(
        "".join(
            node.text or ""
            if node.tag == WORD + "t"
            else {WORD + "tab": "\t", WORD + "br": "\n"}.get(node.tag, "")
            for node in p.iter()
        )
        for p in main.iter(WORD + "p")
    )


def pdf(data):
    reader = PdfReader(BytesIO(data), strict=True)
    require(not reader.is_encrypted and 1 <= len(reader.pages) <= 25)
    # Inspect the reachable object graph without following cyclic parent links forever.
    stack, seen = [reader.trailer], set()
    while stack:
        item = stack.pop()
        if isinstance(item, IndirectObject):
            key = (item.idnum, item.generation)
            if key in seen:
                continue
            seen.add(key)
            require(len(seen) <= 10000)
            item = item.get_object()
        if isinstance(item, DictionaryObject):
            require(
                not {
                    "/JS",
                    "/JavaScript",
                    "/OpenAction",
                    "/AA",
                    "/EmbeddedFiles",
                    "/EF",
                    "/XFA",
                    "/RichMediaContent",
                }.intersection(item)
            )
            require(
                item.get("/S")
                not in ("/Launch", "/JavaScript", "/SubmitForm", "/ImportData", "/GoToR", "/URI")
            )
            stack.extend(item.values())
        elif isinstance(item, ArrayObject):
            stack.extend(item)
    pages = [page.extract_text() for page in reader.pages]
    return "\n".join(pages), any(not page.strip() for page in pages)


def extract(data: bytes) -> Extraction:
    require(0 < len(data) <= MAX_BYTES)
    partial = False
    if data.startswith(b"%PDF-"):
        require(not is_zipfile(BytesIO(data)))
        raw, partial = pdf(data)
    else:
        require(data.startswith(b"PK\x03\x04"))
        raw = docx(data)
    require(len(raw) <= MAX_TEXT and "\x00" not in raw)
    if not raw.strip():
        return Extraction(sections=[], warnings=["no_text"])
    warnings = ["partial_scan"] if partial else []
    sections = []
    seen = set()
    heading, start, pos = "Overview", 0, 0

    def append(stop):
        # Only trim the edges. Spans index the extracted string before any edits.
        left = start + len(raw[start:stop]) - len(raw[start:stop].lstrip())
        end = max(left, start + len(raw[start:stop].rstrip()))
        if end == left:
            warnings.append("empty_section")
        sections.append(Source(heading=heading, text=raw[left:end], span=(left, end)))

    for line in raw.splitlines(keepends=True):
        key = line.strip().rstrip(":").strip().casefold()
        if key in HEADINGS:
            if seen or raw[:pos].strip():
                append(pos)
            if key in seen:
                warnings.append("duplicate_heading")
            seen.add(key)
            heading, start = key.title(), pos + len(line)
        pos += len(line)
    append(len(raw))
    if not seen:
        warnings.append("missing_headings")
    return Extraction(sections=sections, warnings=list(dict.fromkeys(warnings)))


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    try:
        print(extract(sys.stdin.buffer.read(MAX_BYTES + 1)).model_dump_json())
    except Exception:
        sys.exit(2)
