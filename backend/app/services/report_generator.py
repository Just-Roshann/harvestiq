"""Premium PDF decision report generator using ReportLab.

Embeds the official HARVESTIQ logo and produces an executive-grade, transparent
agricultural selling decision document.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

FOREST = colors.HexColor("#14231E")
GOLD = colors.HexColor("#D2B77C")
SAGE = colors.HexColor("#7C9780")
IVORY = colors.HexColor("#F5F3EC")
MUTED = colors.HexColor("#5B6862")
BORDER = colors.HexColor("#D6D2C6")
RED = colors.HexColor("#9B3A32")

LOGO_PATH = Path(__file__).resolve().parent.parent.parent / "assets" / "harvestiq-logo-light.png"


def _inr(val: float | None) -> str:
    if val is None:
        return "—"
    sign = "-" if val < 0 else ""
    num = abs(float(val))
    return f"{sign}INR {num:,.2f}"


def build_analysis_pdf(analysis_data: Dict[str, Any]) -> bytes:
    """Render a complete multi-section HARVESTIQ analysis report to PDF bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"HARVESTIQ Selling Decision Report - {analysis_data.get('analysis_uid', '')}",
        author="HARVESTIQ Multi-Agent Platform",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("HTitle", parent=styles["Heading1"], fontSize=18, textColor=FOREST, spaceAfter=4, leading=22)
    subtitle_style = ParagraphStyle("HSub", parent=styles["Normal"], fontSize=9.5, textColor=MUTED, spaceAfter=8)
    section_style = ParagraphStyle("HSec", parent=styles["Heading2"], fontSize=12, textColor=FOREST, spaceBefore=12, spaceAfter=5, leading=15)
    body_style = ParagraphStyle("HBody", parent=styles["Normal"], fontSize=9.2, textColor=FOREST, leading=13, spaceAfter=4)
    small_style = ParagraphStyle("HSmall", parent=styles["Normal"], fontSize=8, textColor=MUTED, leading=11)

    story: List[Any] = []

    # Header with official logo
    if LOGO_PATH.exists():
        img = RLImage(str(LOGO_PATH), width=58 * mm, height=14 * mm)
        header_tbl = Table(
            [[img, Paragraph(f"<b>DECISION REPORT</b><br/><font size=8 color='#5B6862'>ID: {analysis_data.get('analysis_uid')}<br/>Mode: {str(analysis_data.get('data_mode', 'demo')).upper()}</font>", ParagraphStyle("RH", alignment=2, fontSize=10, textColor=FOREST))]],
            colWidths=[110 * mm, 68 * mm],
        )
        header_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        story.append(header_tbl)
    else:
        story.append(Paragraph("HARVESTIQ — Agricultural Market Intelligence", title_style))

    story.append(Spacer(1, 3 * mm))
    story.append(HRFlowable(width="100%", thickness=1.5, color=GOLD))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Post-Harvest Selling Strategy Analysis", title_style))
    story.append(
        Paragraph(
            f"Generated {str(analysis_data.get('completed_at') or analysis_data.get('created_at', ''))[:19]} UTC  |  "
            f"AI Engine: {analysis_data.get('ai_provider', 'deterministic_demo')}  |  "
            f"Evidence Quality: {str(analysis_data.get('evidence_quality', 'moderate')).upper()}",
            subtitle_style,
        )
    )

    # Input Snapshot Table
    meta_rows = [
        ["Commodity", f"{analysis_data.get('crop_name', '')}", "Quantity", f"{analysis_data.get('quantity_quintals', 0):,.2f} quintals"],
        ["Origin Location", f"{analysis_data.get('origin_location', '')}", "Storage Plan", f"{analysis_data.get('storage_days', 0)} days ({analysis_data.get('storage_type', '')})"],
        ["Local Mandi", f"{analysis_data.get('local_mandi_code', '').title()}", "Alt Mandi", f"{(analysis_data.get('destination_mandi_code') or 'Auto-selected').title()}"],
    ]
    meta_tbl = Table(meta_rows, colWidths=[30 * mm, 59 * mm, 30 * mm, 59 * mm])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), IVORY),
                ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
                ("TEXTCOLOR", (2, 0), (2, -1), MUTED),
                ("TEXTCOLOR", (1, 0), (1, -1), FOREST),
                ("TEXTCOLOR", (3, 0), (3, -1), FOREST),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
                ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_tbl)

    # Executive Recommendation Card
    rec = analysis_data.get("recommendation_payload") or {}
    rec_label = rec.get("recommended_label") or str(analysis_data.get("recommended_strategy", "")).replace("_", " ").title()
    rec_tbl = Table(
        [
            [
                Paragraph(
                    f"<font color='#D2B77C' size='8'><b>RECOMMENDED STRATEGY</b></font><br/>"
                    f"<font color='#FFFFFF' size='14'><b>{rec_label}</b></font><br/>"
                    f"<font color='#EAE7DC' size='8.8'>{rec.get('explanation', 'Evaluated deterministically across market prices, forecast uncertainty, logistics, and storage risk.')}</font>",
                    body_style,
                ),
                Paragraph(
                    f"<font color='#D2B77C' size='8'><b>PROJECTED NET RETURN</b></font><br/>"
                    f"<font color='#FFFFFF' size='13'><b>{_inr(analysis_data.get('recommended_net_return_inr'))}</b></font><br/>"
                    f"<font color='#EAE7DC' size='8'>Confidence: {str(analysis_data.get('evidence_quality', 'moderate')).title()}</font>",
                    ParagraphStyle("RecR", alignment=2, leading=15),
                ),
            ]
        ],
        colWidths=[122 * mm, 56 * mm],
    )
    rec_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), FOREST),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    story.append(Spacer(1, 5 * mm))
    story.append(rec_tbl)

    # Three-Strategy Comparison Table
    story.append(Paragraph("Three-Strategy Financial Comparison (INR)", section_style))
    strategies = analysis_data.get("strategies") or []
    s_rows = [["Rank", "Strategy & Market", "Eff. Qty (qtl)", "Gross Rev.", "Expenses", "Net Return", "Risk"]]
    for s in sorted(strategies, key=lambda x: x.get("rank", 9)):
        s_rows.append(
            [
                f"#{s.get('rank')}",
                f"{s.get('label')}\n({s.get('market_name')})",
                f"{s.get('effective_quantity_quintals', 0):,.2f}",
                _inr(s.get("gross_revenue_inr")),
                _inr(s.get("total_expenses_inr")),
                _inr(s.get("net_return_inr")),
                str(s.get("risk_level", "medium")).upper(),
            ]
        )

    s_tbl = Table(s_rows, colWidths=[12 * mm, 50 * mm, 21 * mm, 27 * mm, 25 * mm, 27 * mm, 16 * mm])
    s_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), FOREST),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.7),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, IVORY]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("ALIGN", (2, 1), (5, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (6, 0), (6, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(s_tbl)

    # Scenario Range
    story.append(Paragraph("Downside / Base / Upside Scenario Bands", section_style))
    sc_rows = [["Strategy", "Downside Case", "Base Case", "Upside Case"]]
    for s in sorted(strategies, key=lambda x: x.get("rank", 9)):
        sc_rows.append([s.get("label", ""), _inr(s.get("downside_net_return_inr")), _inr(s.get("net_return_inr")), _inr(s.get("upside_net_return_inr"))])
    sc_tbl = Table(sc_rows, colWidths=[64 * mm, 38 * mm, 38 * mm, 38 * mm])
    sc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SAGE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, IVORY]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(sc_tbl)

    # Multi-Agent Execution Audit
    story.append(Paragraph("Six-Agent Execution Summary", section_style))
    a_rows = [["#", "Agent", "Status", "Duration", "Key Finding"]]
    for log in sorted(analysis_data.get("agent_logs") or [], key=lambda x: x.get("step_order", 9)):
        a_rows.append(
            [
                str(log.get("step_order", "")),
                log.get("agent_name", ""),
                str(log.get("status", "")).upper(),
                f"{log.get('duration_ms', 0)} ms",
                Paragraph(str(log.get("summary", ""))[:180], small_style),
            ]
        )
    a_tbl = Table(a_rows, colWidths=[8 * mm, 44 * mm, 21 * mm, 17 * mm, 88 * mm])
    a_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), FOREST),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, IVORY]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(a_tbl)

    # Key Factors & Limitations
    factors = rec.get("key_decision_factors") or []
    if factors:
        story.append(Paragraph("Key Decision Factors", section_style))
        for f in factors[:5]:
            story.append(Paragraph(f"• {f}", body_style))

    limitations = analysis_data.get("warnings_json") or rec.get("limitations") or []
    if limitations:
        story.append(Paragraph("Data Transparency & Limitations", section_style))
        for w in limitations[:6]:
            story.append(Paragraph(f"• {w}", small_style))

    story.append(Spacer(1, 5 * mm))
    story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER))
    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            "<b>Disclaimer:</b> HARVESTIQ provides decision-support estimates based on documented assumptions and available market/forecast data. "
            "Projected net returns are NOT guaranteed profits. Always verify live mandi auction rates, moisture deductions, and freight quotes before committing produce. "
            "In DEMO mode, simulated reference data is explicitly labelled.",
            ParagraphStyle("Disc", fontSize=7.2, textColor=RED if analysis_data.get("data_mode") == "demo" else MUTED, leading=10),
        )
    )

    doc.build(story)
    return buf.getvalue()
