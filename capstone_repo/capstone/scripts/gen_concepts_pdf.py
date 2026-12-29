"""Render docs/01_software_engineering_concepts.md into a polished PDF using ReportLab.

Approach: parse the Markdown into (heading, body) sections and lay them out with a
custom canvas that supports headings, formatting and clean page breaks.
"""
from __future__ import annotations

import os
import re
import textwrap
from html import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

SRC = "/home/user/capstone/docs/01_software_engineering_concepts.md"
OUT = "/home/user/capstone/docs/software_engineering_concepts.pdf"

# ---------------------------------------------------------------------------
# Parse
# ---------------------------------------------------------------------------
with open(SRC, "r", encoding="utf-8") as f:
    md = f.read()

# Split by main top-level "# " headings
sections = re.split(r"(?m)^# ", md)
title_section = sections[0]  # preamble before first #
parsed = []  # list of (level, heading, body)
for raw in sections[1:]:
    lines = raw.splitlines()
    h = lines[0].strip()
    body = "\n".join(lines[1:]).strip()
    parsed.append((1, h, body))

# Subdivide body on "## "
for level, heading, body in parsed[:]:
    chunks = re.split(r"(?m)^## ", body)
    intro = chunks[0].strip()
    parsed_sub = [(level, heading, intro)]
    for c in chunks[1:]:
        lines = c.splitlines()
        sub_h = lines[0].strip()
        sub_b = "\n".join(lines[1:]).strip()
        parsed_sub.append((level + 1, sub_h, sub_b))
    parsed.remove((level, heading, body))
    parsed.extend(parsed_sub)

# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
PAGE_W, PAGE_H = LETTER
styles = getSampleStyleSheet()

style_h1 = ParagraphStyle(
    "h1", parent=styles["Heading1"], fontSize=22, leading=26,
    textColor=colors.HexColor("#0B3D91"), spaceAfter=12, spaceBefore=18,
)
style_h2 = ParagraphStyle(
    "h2", parent=styles["Heading2"], fontSize=16, leading=20,
    textColor=colors.HexColor("#1B5E20"), spaceAfter=10, spaceBefore=18,
)
style_body = ParagraphStyle(
    "body", parent=styles["BodyText"], fontSize=10.5, leading=15,
    textColor=colors.HexColor("#1A1A1A"), spaceAfter=8,
)
style_label = ParagraphStyle(
    "label", parent=styles["BodyText"], fontSize=10, leading=13,
    textColor=colors.HexColor("#6A1B9A"), spaceAfter=4,
    fontName="Helvetica-Bold",
)
style_meta = ParagraphStyle(
    "meta", parent=styles["BodyText"], fontSize=9, leading=12,
    textColor=colors.HexColor("#888888"),
)


def md_to_html(text: str) -> str:
    """Light Markdown → HTML conversion for Paragraph rendering."""
    # escape first
    text = escape(text)
    # **bold** -> <b>
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    # *italic* -> <i>
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)
    # `code` -> <font>
    text = re.sub(r"`([^`]+)`", r"<font face='Courier'>\1</font>", text)
    # bullets
    text = re.sub(r"(?m)^- ", "• ", text)
    # line breaks
    text = text.replace("\n", "<br/>")
    return text


flow = []
flow.append(Paragraph("The Complete Beginner&rsquo;s Guide to System Design &amp; Backend Concepts",
                      style_h1))
flow.append(Paragraph(
    "111 interview-ready concepts &mdash; each explained like you&rsquo;re a beginner "
    "and walking into a data-scientist interview tomorrow.",
    style_meta))
flow.append(Spacer(1, 0.2 * inch))
flow.append(Paragraph(
    md_to_html(title_section), style_body))
flow.append(PageBreak())

for level, heading, body in parsed:
    style_h = style_h1 if level == 1 else style_h2
    flow.append(Paragraph(f"{escape(heading)}", style_h))
    # Body may contain "**Definition:**" and "**Example:**" segments, render as one block
    flow.append(Paragraph(md_to_html(body), style_body))
    flow.append(Spacer(1, 0.1 * inch))


# ---------------------------------------------------------------------------
# Cover page chrome
# ---------------------------------------------------------------------------
def first_page(canv, doc):
    canv.saveState()
    canv.setFillColor(colors.HexColor("#0B3D91"))
    canv.rect(0, PAGE_H - 1.2 * inch, PAGE_W, 1.2 * inch, fill=1, stroke=0)
    canv.setFillColor(colors.white)
    canv.setFont("Helvetica-Bold", 22)
    canv.drawString(0.6 * inch, PAGE_H - 0.7 * inch,
                    "System Design & Backend Concepts")
    canv.setFont("Helvetica", 11)
    canv.drawString(0.6 * inch, PAGE_H - 1.0 * inch,
                    "111 beginner-friendly concepts & examples for the data-scientist interview")
    canv.setFillColor(colors.HexColor("#999999"))
    canv.setFont("Helvetica-Oblique", 9)
    canv.drawString(0.6 * inch, 0.5 * inch,
                    f"v1.0  &middot;  rendered {os.path.basename(OUT)}")
    canv.restoreState()


def later_pages(canv, doc):
    canv.saveState()
    canv.setStrokeColor(colors.HexColor("#DDDDDD"))
    canv.line(0.6 * inch, 0.6 * inch, PAGE_W - 0.6 * inch, 0.6 * inch)
    canv.setFont("Helvetica", 9)
    canv.setFillColor(colors.HexColor("#777777"))
    canv.drawString(0.6 * inch, 0.4 * inch,
                    "Software Engineering Concepts for Data Scientists")
    canv.drawRightString(PAGE_W - 0.6 * inch, 0.4 * inch, f"Page {doc.page}")
    canv.restoreState()


# Insert a callback so first page = different chrome
class _ChromoDoc(SimpleDocTemplate):
    pass


doc = _ChromoDoc(
    OUT, pagesize=LETTER,
    leftMargin=0.7 * inch, rightMargin=0.7 * inch,
    topMargin=1.4 * inch, bottomMargin=0.9 * inch,
    title="System Design & Backend Concepts",
    author="Capstone Contributors",
)
doc.build(flow, onFirstPage=first_page, onLaterPages=later_pages)
print(f"PDF -> {OUT}  ({os.path.getsize(OUT)/1024:.1f} KB)")
