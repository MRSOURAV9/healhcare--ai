from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Table,
    TableStyle
)

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from reportlab.platypus.flowables import HRFlowable

# -----------------------------
# PDF FILE NAME
# -----------------------------
pdf_path = "Updated_CVRU_Healthcare_Synopsis.pdf"

# -----------------------------
# DOCUMENT SETUP
# -----------------------------
doc = SimpleDocTemplate(
    pdf_path,
    pagesize=A4,
    rightMargin=40,
    leftMargin=40,
    topMargin=30,
    bottomMargin=30
)

styles = getSampleStyleSheet()

# -----------------------------
# STYLES
# -----------------------------
title_style = ParagraphStyle(
    "TitleStyle",
    parent=styles["Heading1"],
    fontName="Times-Bold",
    fontSize=24,
    leading=30,
    alignment=TA_CENTER,
    spaceAfter=14
)

sub_style = ParagraphStyle(
    "SubStyle",
    parent=styles["BodyText"],
    fontName="Times-Bold",
    fontSize=13,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#b87333"),
    leading=18
)

normal_center = ParagraphStyle(
    "NormalCenter",
    parent=styles["BodyText"],
    fontName="Times-Roman",
    fontSize=12,
    alignment=TA_CENTER,
    leading=18
)

chapter_style = ParagraphStyle(
    "Chapter",
    parent=styles["Heading1"],
    fontName="Times-Bold",
    fontSize=26,
    alignment=TA_CENTER,
    leading=30,
    spaceAfter=16
)

heading_style = ParagraphStyle(
    "Heading",
    parent=styles["Heading2"],
    fontName="Times-Bold",
    fontSize=16,
    leading=22,
    spaceAfter=10
)

body_style = ParagraphStyle(
    "Body",
    parent=styles["BodyText"],
    fontName="Times-Roman",
    fontSize=12,
    leading=22
)

story = []

# -----------------------------
# COVER PAGE
# -----------------------------
story.append(Paragraph("DR. C.V. RAMAN UNIVERSITY", title_style))

story.append(
    Paragraph(
        "BIHAR, VAISHALI // AN AISECT GROUP UNIVERSITY",
        sub_style
    )
)

story.append(Spacer(1, 0.12 * inch))

story.append(
    Paragraph(
        "Recognized by : UGC     Approved by : AICTE, New Delhi",
        normal_center
    )
)

story.append(Spacer(1, 0.12 * inch))

story.append(
    HRFlowable(
        width="100%",
        thickness=2,
        color=colors.HexColor("#183153")
    )
)

story.append(Spacer(1, 0.5 * inch))

story.append(
    Paragraph(
        "A PROJECT SYNOPSIS OF MAJOR PROJECT",
        heading_style
    )
)

story.append(Paragraph("ON", normal_center))

story.append(Spacer(1, 0.25 * inch))

story.append(
    Paragraph(
        "“AI-POWERED SMART HEALTHCARE ASSISTANT WITH CLINICAL DOCUMENT INTELLIGENCE AND CONVERSATIONAL ANALYTICS”",
        chapter_style
    )
)

story.append(Spacer(1, 0.3 * inch))

story.append(
    Paragraph(
        "Submitted in Partial Fulfillment of the Requirements for the Award of the Degree",
        normal_center
    )
)

story.append(Paragraph("of", normal_center))

story.append(Spacer(1, 0.1 * inch))

story.append(
    Paragraph(
        "BACHELOR OF TECHNOLOGY",
        heading_style
    )
)

story.append(Paragraph("in", normal_center))

story.append(
    Paragraph(
        "COMPUTER SCIENCE AND ENGINEERING",
        heading_style
    )
)

story.append(
    Paragraph(
        "(BATCH: 2022-2026 / 8th SEMESTER)",
        normal_center
    )
)

story.append(Spacer(1, 0.4 * inch))

story.append(
    Paragraph(
        "<b>SUBMITTED BY:</b>",
        body_style
    )
)

# -----------------------------
# TABLE
# -----------------------------
table_data = [
    ["S. No.", "STUDENT NAME", "ENROLLMENT NO.", "ROLL NO."],
    ["1", "__________________", "__________________", "__________________"],
    ["2", "__________________", "__________________", "__________________"],
    ["3", "__________________", "__________________", "__________________"]
]

table = Table(
    table_data,
    colWidths=[60, 180, 140, 120],
    rowHeights=35
)

table.setStyle(
    TableStyle([
        ('GRID', (0,0), (-1,-1), 1, colors.black),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#e6e6e6")),
        ('FONTNAME', (0,0), (-1,0), 'Times-Bold'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ])
)

story.append(table)

story.append(Spacer(1, 0.45 * inch))

story.append(
    Paragraph(
        "<b>SUBMITTED TO:</b>",
        body_style
    )
)

story.append(
    Paragraph(
        "<b>PROF. SAURAV KUMAR</b>",
        body_style
    )
)

story.append(
    Paragraph(
        "Assistant Professor, CSE Department",
        body_style
    )
)

story.append(Spacer(1, 0.6 * inch))

story.append(
    Paragraph(
        "<font size='26'><b>CVRU</b></font>",
        normal_center
    )
)

# -----------------------------
# NEW PAGE
# -----------------------------
story.append(PageBreak())

story.append(
    Paragraph(
        "DECLARATION",
        chapter_style
    )
)

declaration = """
We hereby declare that the project synopsis titled
“AI-Powered Smart Healthcare Assistant”
is an original and authentic record of conceptual work.
"""

story.append(
    Paragraph(
        declaration,
        body_style
    )
)

# -----------------------------
# BUILD PDF
# -----------------------------
doc.build(story)

print("PDF Generated Successfully!")
print("Saved as:", pdf_path)