"""Fixed, plain text Classic resume. Executed only inside a sandbox child."""

import json
import sys
from io import BytesIO
from pathlib import Path

import reportlab
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

WIDTH, HEIGHT = A4
LEFT = 50
LINE = WIDTH - LEFT * 2


def lines(value, font, size):
    face = pdfmetrics.getFont(font).face
    for paragraph in value.splitlines():
        line = ""
        for word in paragraph.split():
            if any(not face.charToGlyph.get(ord(c)) for c in word):
                raise ValueError("Unsupported character")
            candidate = (line + " " + word).strip()
            if pdfmetrics.stringWidth(candidate, font, size) <= LINE:
                line = candidate
                continue
            if line:
                yield line
            line = ""
            for c in word:
                if pdfmetrics.stringWidth(line + c, font, size) > LINE:
                    yield line
                    line = ""
                line += c
        if line:
            yield line


def render(name, sections):
    fonts = Path(reportlab.__file__).parent / "fonts"
    for font in ("Vera", "VeraBd"):
        pdfmetrics.registerFont(TTFont(font, str(fonts / (font + ".ttf"))))
    out = BytesIO()
    page = Canvas(out, pagesize=A4, invariant=1)
    page.setTitle("Resume")
    y = HEIGHT - 56

    def space(needed):
        nonlocal y
        if y - needed < 40:
            page.showPage()
            y = HEIGHT - 56

    def paragraph(value, bold=False, size=11, color="#203345"):
        nonlocal y
        font = "VeraBd" if bold else "Vera"
        for line in lines(value, font, size):
            space(size + 6)
            page.setFillColor(color)
            page.setFont(font, size)
            page.drawString(LEFT, y, line)
            y -= size + 6

    paragraph(name or "Resume", True, 22)
    page.setStrokeColor("#11756C")
    page.setLineWidth(2)
    page.line(LEFT, y, WIDTH - LEFT, y)
    y -= 31
    last = None
    for section in sections:
        if section["heading"] != last:
            space(40)
            last = section["heading"]
            paragraph(last, True, 12, "#10645F")
        paragraph(section["text"])
        y -= 12
    page.save()
    return out.getvalue()


if __name__ == "__main__":
    sys.stdout.buffer.write(render(**json.load(sys.stdin)))
