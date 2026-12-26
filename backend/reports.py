"""In-memory RetailLens PDF report built from dashboard aggregates."""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TEAL = colors.HexColor("#0f766e")
INK = colors.HexColor("#172033")
MUTED = colors.HexColor("#64748b")
GRID = colors.HexColor("#e2e8f0")
BLUE = colors.HexColor("#2563eb")


def _money(value: float | int) -> str:
    return f"INR {value:,.2f}"


def _short(text: str, max_chars: int = 44) -> str:
    return text if len(text) <= max_chars else text[:max_chars - 1] + "..."


class MonthTrend(Flowable):
    def __init__(self, rows: list[dict], width: float):
        super().__init__()
        self.rows = rows
        self.width = width
        self.height = 190

    def draw(self):
        c = self.canv
        left, bottom, top = 48, 33, 168
        chart_width = self.width - left - 12
        chart_height = top - bottom
        peak = max((float(row["revenue"]) for row in self.rows), default=0)
        peak = peak or 1
        c.setFont("Helvetica", 8)
        for step in range(4):
            y = bottom + chart_height * step / 3
            c.setStrokeColor(GRID); c.line(left, y, left + chart_width, y)
            c.setFillColor(MUTED); c.drawRightString(left - 5, y - 3, f"{peak * step / 3:,.0f}")
        if not self.rows:
            c.setFillColor(MUTED); c.drawCentredString(self.width / 2, 95, "No monthly revenue in this selection")
            return
        points = []
        for index, row in enumerate(self.rows):
            x = left + chart_width * (index / max(len(self.rows) - 1, 1))
            y = bottom + chart_height * float(row["revenue"]) / peak
            points.append((x, y))
        c.setStrokeColor(TEAL); c.setLineWidth(2)
        path = c.beginPath(); path.moveTo(*points[0])
        for point in points[1:]: path.lineTo(*point)
        c.drawPath(path)
        c.setFillColor(TEAL)
        for x, y in points: c.circle(x, y, 2.5, fill=1, stroke=0)
        stride = max(1, (len(points) + 6) // 7)
        c.setFillColor(MUTED)
        for index, row in enumerate(self.rows):
            if index % stride == 0:
                c.drawCentredString(points[index][0], 17, row["month"])


class RevenueBars(Flowable):
    def __init__(self, rows: list[dict], label_key: str, width: float):
        super().__init__()
        self.rows = rows
        self.label_key = label_key
        self.width = width
        self.height = max(45, len(rows) * 39 + 8)

    def draw(self):
        c = self.canv
        if not self.rows:
            c.setFillColor(MUTED); c.setFont("Helvetica", 9)
            c.drawString(0, self.height - 20, "No revenue in this selection")
            return
        peak = max((float(row["revenue"]) for row in self.rows), default=0) or 1
        bar_width = self.width - 130
        for index, row in enumerate(self.rows):
            y = self.height - 27 - index * 39
            c.setFillColor(INK); c.setFont("Helvetica", 9)
            c.drawString(0, y + 11, _short(str(row[self.label_key])))
            c.setFillColor(MUTED); c.setFont("Helvetica", 8)
            c.drawRightString(self.width, y + 11, _money(row["revenue"]))
            c.setFillColor(GRID); c.roundRect(0, y - 1, bar_width, 8, 4, fill=1, stroke=0)
            c.setFillColor(BLUE if self.label_key == "product_name" else TEAL)
            c.roundRect(0, y - 1, max(1, bar_width * float(row["revenue"]) / peak), 8, 4, fill=1, stroke=0)


def _page(canvas, doc):
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(GRID); canvas.line(42, 35, width - 42, 35)
    canvas.setFont("Helvetica", 8); canvas.setFillColor(MUTED)
    canvas.drawString(42, 23, "RetailLens | Sales analytics")
    canvas.drawRightString(width - 42, 23, f"Page {doc.page}")
    canvas.restoreState()


def build_report(dataset: dict[str, Any], filters: dict[str, Any], bounds: dict[str, Any], dashboard: dict[str, Any]) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=42, rightMargin=42, topMargin=45, bottomMargin=50)
    width = A4[0] - 84
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=25, textColor=INK, alignment=TA_LEFT, spaceAfter=10))
    styles.add(ParagraphStyle(name="SectionHead", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=INK, spaceBefore=15, spaceAfter=8))
    styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontName="Helvetica", fontSize=9, leading=13, textColor=INK, spaceAfter=6))
    styles.add(ParagraphStyle(name="MutedSmall", parent=styles["BodySmall"], textColor=MUTED))
    p = lambda value, style="BodySmall": Paragraph(escape(str(value)), styles[style])
    story: list[Any] = [
        p("RetailLens", "MutedSmall"),
        p("Sales Analytics Report", "ReportTitle"),
        p(f"Generated {datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')}"),
        p(f"Dataset: {dataset['name']} ({'synthetic sample' if dataset['is_synthetic'] else 'uploaded CSV'})"),
        p(f"Selected period: {filters.get('start_date') or bounds.get('min_date') or 'All'} to {filters.get('end_date') or bounds.get('max_date') or 'All'}"),
        p(f"Category: {filters.get('category') or 'All categories'}"),
    ]
    if dataset["is_synthetic"]:
        story.append(p("Synthetic data is for demonstration only and does not describe real market demand.", "MutedSmall"))
    story += [p("Executive summary", "SectionHead")]
    kpis = dashboard["kpis"]
    table = Table([
        ["Total revenue", "Total orders", "Units sold", "Average order value"],
        [_money(kpis["revenue"]), f"{kpis['orders']:,}", f"{kpis['units']:,}", _money(kpis["average_order_value"])],
    ], colWidths=[width / 4] * 4, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
        ("TEXTCOLOR", (0, 0), (-1, 0), MUTED),
        ("TEXTCOLOR", (0, 1), (-1, 1), INK),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, 1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 11),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, GRID),
    ]))
    story += [table, p("Visual analytics", "SectionHead"), KeepTogether([p("Monthly revenue trend (INR)", "BodySmall"), MonthTrend(dashboard["monthly_revenue"], width)])]
    categories = dashboard["category_revenue"]
    shown_categories = categories[:10]
    story.append(KeepTogether([p("Revenue by category (INR)", "SectionHead"), RevenueBars(shown_categories, "category", width)]))
    if len(categories) > 10:
        story.append(p(f"Showing the 10 highest revenue categories of {len(categories)} total.", "MutedSmall"))
    story.append(KeepTogether([p("Top five products by revenue (INR)", "SectionHead"), RevenueBars(dashboard["top_products"], "product_name", width)]))
    insight_block = [p("Statistical insights", "SectionHead")]
    insight_block.extend(p("- " + item) for item in dashboard["insights"]["items"])
    story.append(KeepTogether(insight_block))
    story += [
        p("Data summary", "SectionHead"),
        p(f"Processed sales records in this report: {kpis['orders']:,}."),
        p(f"Dataset source rows: {dataset['total_rows']:,}; saved rows: {dataset['valid_rows']:,}; exact duplicates removed: {dataset['duplicates_removed']:,}; invalid rows rejected: {dataset['invalid_rows']:,}."),
        p("Revenue is gross sales (quantity x unit price), not profit. Each row is one receipt containing one product type.", "MutedSmall"),
    ]
    doc.build(story, onFirstPage=_page, onLaterPages=_page)
    return buffer.getvalue()
