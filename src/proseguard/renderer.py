#!/usr/bin/env python3
"""Ligature-safe A4 PDF renderer and pypdf text-extraction verifier for
ProseGuard JSON documents.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

FONT_CANDIDATES = [
    {
        "normal": "/System/Library/Fonts/Supplemental/Arial.ttf",
        "bold": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "italic": "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
        "boldItalic": "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf",
    },
    {
        "normal": "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "bold": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "italic": "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
        "boldItalic": "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf",
    },
    {
        "normal": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "italic": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
        "boldItalic": "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf",
    },
]


def find_font_family() -> dict[str, str]:
    """Locate an installed TrueType sans-serif family for ligature-safe embedding."""
    for candidate in FONT_CANDIDATES:
        if all(Path(p).exists() for p in candidate.values()):
            return candidate
    sys.exit("Error: no supported TTF font family found (Arial, Liberation Sans, or DejaVu Sans).")


def register_fonts() -> str:
    """Register TTF font family in ReportLab and return family name."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    fonts = find_font_family()
    family = "ProseSans"
    pdfmetrics.registerFont(TTFont(family, fonts["normal"]))
    pdfmetrics.registerFont(TTFont(f"{family}-Bold", fonts["bold"]))
    pdfmetrics.registerFont(TTFont(f"{family}-Italic", fonts["italic"]))
    pdfmetrics.registerFont(TTFont(f"{family}-BoldItalic", fonts["boldItalic"]))
    pdfmetrics.registerFontFamily(
        family,
        normal=family,
        bold=f"{family}-Bold",
        italic=f"{family}-Italic",
        boldItalic=f"{family}-BoldItalic",
    )
    return family


def render_letter_pdf(json_path: Path, out_pdf: Path) -> None:
    """Render a ProseGuard JSON document as a single-page A4 letter or statement."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate

    family = register_fonts()
    doc_data = json.loads(json_path.read_text(encoding="utf-8"))
    meta = doc_data.get("metadata", {})
    sections = doc_data.get("sections", {})

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=21 * mm,
        rightMargin=21 * mm,
        topMargin=19 * mm,
        bottomMargin=17 * mm,
        title=f"{meta.get('name', 'Document')} - {meta.get('title', '')}".strip(" -"),
        author=meta.get("name", ""),
    )

    ink = colors.HexColor("#18181B")
    muted = colors.HexColor("#52525B")
    accent = colors.HexColor("#1E3A5F")
    rule_color = colors.HexColor("#D4D4D8")

    s_name = ParagraphStyle("Name", fontName=f"{family}-Bold", fontSize=15, leading=18, textColor=ink, spaceAfter=2)
    s_contact = ParagraphStyle("Contact", fontName=family, fontSize=9.2, leading=12.5, textColor=muted, spaceAfter=7)
    s_title = ParagraphStyle("Title", fontName=f"{family}-Bold", fontSize=11, leading=14, textColor=accent, spaceBefore=7, spaceAfter=1.5)
    s_recipient = ParagraphStyle("Recipient", fontName=family, fontSize=9.8, leading=13, textColor=muted, spaceAfter=13)
    s_body = ParagraphStyle("Body", fontName=family, fontSize=10.3, leading=14.6, textColor=ink, spaceAfter=9.5)
    s_salutation = ParagraphStyle("Salutation", parent=s_body, spaceAfter=9)
    s_signoff = ParagraphStyle("Signoff", parent=s_body, spaceBefore=4, spaceAfter=2)

    story = []
    if meta.get("name"):
        story.append(Paragraph(escape(meta["name"]), s_name))
    if meta.get("contact"):
        story.append(Paragraph(escape(meta["contact"]), s_contact))
    if story:
        story.append(HRFlowable(width="100%", thickness=0.6, color=rule_color, spaceBefore=0, spaceAfter=0))
    if meta.get("title"):
        story.append(Paragraph(escape(meta["title"]), s_title))
    if meta.get("recipient"):
        story.append(Paragraph(escape(meta["recipient"]), s_recipient))
    if meta.get("salutation"):
        story.append(Paragraph(escape(meta["salutation"]), s_salutation))

    for sec_id in doc_data.get("section_order", []):
        text = " ".join(sections.get(sec_id, []))
        if text:
            story.append(Paragraph(escape(text), s_body))

    if meta.get("signoff"):
        story.append(Paragraph(escape(meta["signoff"]), s_signoff))
    if meta.get("signature"):
        story.append(Paragraph(escape(meta["signature"]), s_body))

    pdf.build(story)


def verify_pdf(pdf_path: Path) -> dict:
    """Inspect page count and ligature-prone character extraction via pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    counts = {tok: text.lower().count(tok) for tok in ("ti", "fi", "ft", "ff")}
    return {
        "file": pdf_path.name,
        "pages": len(reader.pages),
        "chars": len(text),
        "ligatures": counts,
        "text": text,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Render ProseGuard JSON to ligature-safe A4 PDF")
    parser.add_argument("json_doc", help="Input doc_editor JSON file")
    parser.add_argument("out_pdf", help="Output PDF file path")
    args = parser.parse_args()

    json_path = Path(args.json_doc)
    out_pdf = Path(args.out_pdf)
    render_letter_pdf(json_path, out_pdf)
    info = verify_pdf(out_pdf)
    print(f"Rendered {info['file']}: {info['pages']} page(s), {info['chars']} chars, ligatures={info['ligatures']}")


if __name__ == "__main__":
    main()
