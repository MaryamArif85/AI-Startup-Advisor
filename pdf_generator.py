import io
import re
from typing import Any, Dict, Optional

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# Color Palette
COLORS = {
    "primary": HexColor("#1e293b"),  # Deep Slate
    "accent": HexColor("#2563eb"),   # Vibrant Blue
    "body": HexColor("#334155"),     # Readable Dark Gray
    "muted": HexColor("#64748b"),    # Muted Gray
    "bg_alt": HexColor("#f8fafc"),   # Soft Gray Tint
    "white": HexColor("#ffffff"),
}


def _to_model_dict(value: Any) -> Dict[str, Any]:
    """Normalize Pydantic models or dicts into a dictionary."""
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return {}


def create_header_footer(canvas, doc):
    """Draws running header and page numbers on every page."""
    canvas.saveState()

    # Running Header Accent Line
    canvas.setStrokeColor(COLORS["accent"])
    canvas.setLineWidth(1)
    canvas.line(54, 792 - 36, 612 - 54, 792 - 36)

    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(COLORS["muted"])
    canvas.drawString(54, 792 - 30, "A1 STARTUP STRATEGY ADVISOR — CONFIDENTIAL REPORT")

    # Footer
    canvas.setFont("Helvetica", 9)
    canvas.drawCentredString(612 / 2, 36, f"Page {doc.page}")
    canvas.restoreState()


def generate_pdf_report(
    state_data: Dict[str, Any],
    markdown_report: Optional[str] = None,
) -> bytes:
    """Generates a PDF document in memory and returns raw PDF bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )

    usable_width = 612 - 108  # 504 pt
    getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=26,
        textColor=COLORS["primary"],
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=COLORS["muted"],
        spaceAfter=15,
    )
    h1_style = ParagraphStyle(
        "Heading1",
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=COLORS["primary"],
        spaceBefore=14,
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=COLORS["body"],
        spaceAfter=6,
        alignment=TA_JUSTIFY,
    )
    table_cell = ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=COLORS["body"],
    )
    table_head = ParagraphStyle(
        "TableHead",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=COLORS["white"],
    )

    story = []

    # 1. Document Header Banner
    user_idea = state_data.get("user_idea", "Startup Advisory Brief")
    story.append(Paragraph("Startup Strategy Report", title_style))
    story.append(Paragraph(f"Concept: <i>{user_idea}</i>", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=COLORS["accent"], spaceAfter=15))

    # 2. Executive Summary Metrics Table (Pydantic-safe)
    val = _to_model_dict(state_data.get("validation"))
    mr = _to_model_dict(state_data.get("market_research"))
    fin = _to_model_dict(state_data.get("financial_plan"))

    metrics_data = [
        [
            Paragraph("Metric / Dimension", table_head),
            Paragraph("Agent Insights & Estimates", table_head),
        ],
        [
            Paragraph("Feasibility Score", table_cell),
            Paragraph(f"<b>{val.get('feasibility_score', 'N/A')}/10</b>", table_cell),
        ],
        [
            Paragraph("Target Market (TAM)", table_cell),
            Paragraph(str(mr.get("tam", "N/A")), table_cell),
        ],
        [
            Paragraph("Serviceable Market (SAM)", table_cell),
            Paragraph(str(mr.get("sam", "N/A")), table_cell),
        ],
        [
            Paragraph("Break-Even Horizon", table_cell),
            Paragraph(f"Month {fin.get('break_even_month', 'N/A')}", table_cell),
        ],
    ]

    metrics_table = Table(metrics_data, colWidths=[150, usable_width - 150])
    metrics_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COLORS["primary"]),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [COLORS["white"], COLORS["bg_alt"]]),
        ("GRID", (0, 0), (-1, -1), 0.5, COLORS["muted"]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(metrics_table)
    story.append(Spacer(1, 15))

    # 3. Parse Markdown Content into PDF Flowables
    if markdown_report:
        for line in markdown_report.split("\n"):
            line_str = line.strip()
            if not line_str:
                continue

            if line_str.startswith("# "):
                continue
            if line_str.startswith("## "):
                section_title = line_str.replace("## ", "", 1)
                story.append(Paragraph(section_title, h1_style))
                story.append(HRFlowable(width="100%", thickness=0.5, color=COLORS["muted"], spaceAfter=8))
            elif line_str.startswith("- ") or line_str.startswith("* "):
                bullet_text = line_str[2:]
                clean_text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", bullet_text)
                story.append(Paragraph(f"• {clean_text}", body_style))
            else:
                clean_text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", line_str)
                story.append(Paragraph(clean_text, body_style))
                story.append(Spacer(1, 4))

    doc.build(story, onFirstPage=create_header_footer, onLaterPages=create_header_footer)
    buffer.seek(0)
    return buffer.getvalue()