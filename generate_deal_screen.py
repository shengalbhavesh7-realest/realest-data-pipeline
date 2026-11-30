import os
from datetime import datetime
import openpyxl
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Table, TableStyle, Paragraph
from reportlab.lib.styles import ParagraphStyle

# ==========================================
# CONFIGURATION
# ==========================================
EXCEL_PATH = "Atul_Life_Phase_I_Feasibility_Model_V2.xlsx"
LOGO_PATH = "Realest OG logo.jpg"
OUTPUT_PDF = "REALEST_Deal_Screen_Atul_Life_Phase_1_Final.pdf"

PROJECT_NAME = "Atul Life Phase 1 — Nahur, Mulund West"
PROJECT_META = "MahaRERA: P51800055779  |  Valuation Date: Nov 2026"
VERDICT = "RENEGOTIATE"  # Options: PROCEED, RENEGOTIATE, WALK AWAY
ASKING_BENCHMARK = 27638

# ==========================================
# COLOR PALETTE (Light-Mode Institutional)
# ==========================================
BG_LIGHT = colors.HexColor("#FAFAFA")
CARD_BG = colors.HexColor("#FFFFFF")
TEXT_DARK = colors.HexColor("#111111")
TEXT_MUTED = colors.HexColor("#555555")
BORDER_GRAY = colors.HexColor("#D8DCE0")
HEADER_BG = colors.HexColor("#14171A")
ROW_ALT = colors.HexColor("#F3F5F7")

ACCENT_AMBER = colors.HexColor("#D97706")
ACCENT_RED = colors.HexColor("#DC2626")
ACCENT_GREEN = colors.HexColor("#059669")

# ==========================================
# FONT SETUP (Segoe UI supports ₹ natively)
# ==========================================
def register_fonts():
    win_fonts = "C:/Windows/Fonts"
    try:
        pdfmetrics.registerFont(TTFont("Sans", os.path.join(win_fonts, "segoeui.ttf")))
        pdfmetrics.registerFont(TTFont("Sans-Bold", os.path.join(win_fonts, "segoeuib.ttf")))
        return "Sans", "Sans-Bold", "Sans", "Sans-Bold", "₹"
    except Exception:
        return "Helvetica", "Helvetica-Bold", "Courier", "Courier-Bold", "Rs. "

FONT_REG, FONT_BOLD, FONT_NUM, FONT_NUM_B, CURR = register_fonts()

# ==========================================
# LOAD EXCEL DATA
# ==========================================
def load_data(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws_out = wb["PDF_OUT"]
    ws_comps = wb["Raw Comps"]

    data = {
        "carpet": float(ws_out["B2"].value or 0),
        "adj_cost": float(ws_out["B3"].value or 0),
        "breakeven": float(ws_out["B4"].value or 0),
        "igr_rate": float(ws_out["B5"].value or 0),
        "margin": float(ws_out["B6"].value or 0),
        "xnpv": float(ws_out["B7"].value or 0),
        "horizon": int(ws_out["B8"].value or 0),
        "civil_cost": float(ws_out["B11"].value or 0),
        "dev_cost": float(ws_out["B12"].value or 0),
        "contingency": float(ws_out["B13"].value or 0),
        "total_cost": float(ws_out["B14"].value or 0),
        "bear_xnpv": float(ws_out["B17"].value or 0),
        "base_xnpv": float(ws_out["B18"].value or 0),
        "bull_xnpv": float(ws_out["B19"].value or 0),
        "comps": []
    }

    for row in ws_comps.iter_rows(min_row=2, max_row=6, values_only=True):
        if row[0]:
            data["comps"].append(row)

    return data

def format_period(val):
    if isinstance(val, datetime):
        return val.strftime("%b %Y")
    if val is None or str(val).strip() == "":
        return "—"
    return str(val).strip()

# ==========================================
# DRAWING HELPERS
# ==========================================
def draw_footer(c, width, page_num):
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(0.5)
    c.line(12 * mm, 14 * mm, width - 12 * mm, 14 * mm)
    c.setFont(FONT_REG, 7.5)
    c.setFillColor(TEXT_MUTED)
    c.drawString(12 * mm, 9 * mm, "REALEST  |  Institutional Real Estate Underwriting  |  Confidential")
    c.drawRightString(width - 12 * mm, 9 * mm, f"Page {page_num} of 2")

def draw_section_title(c, x, y, title):
    c.setFont(FONT_BOLD, 9.5)
    c.setFillColor(TEXT_DARK)
    c.drawString(x, y, title.upper())
    c.setStrokeColor(TEXT_DARK)
    c.setLineWidth(1)
    c.line(x, y - 2 * mm, x + 186 * mm, y - 2 * mm)

def draw_kpi_card(c, x, y, w, h, label, value, subtext, val_color=TEXT_DARK):
    c.setFillColor(CARD_BG)
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(0.6)
    c.roundRect(x, y, w, h, 2, stroke=1, fill=1)

    c.setFont(FONT_BOLD, 6.8)
    c.setFillColor(TEXT_MUTED)
    c.drawString(x + 3 * mm, y + h - 5.5 * mm, label)

    c.setFont(FONT_NUM_B, 13.5)
    c.setFillColor(val_color)
    c.drawString(x + 3 * mm, y + h - 13 * mm, value)

    c.setFont(FONT_REG, 7.2)
    c.setFillColor(TEXT_MUTED)
    c.drawString(x + 3 * mm, y + 3.5 * mm, subtext)

# ==========================================
# BUILD PDF
# ==========================================
def build_pdf(data):
    c = canvas.Canvas(OUTPUT_PDF, pagesize=A4)
    w, h = A4
    margin = 12 * mm
    usable_w = w - 2 * margin

    # ---------------- PAGE 1 ----------------
    c.setFillColor(BG_LIGHT)
    c.rect(0, 0, w, h, stroke=0, fill=1)

    # 1. Header Strip
    y_top = h - 12 * mm
    if os.path.exists(LOGO_PATH):
        c.drawImage(LOGO_PATH, margin, y_top - 13 * mm, width=34 * mm, height=13 * mm, preserveAspectRatio=True, mask='auto')
    else:
        c.setFont(FONT_BOLD, 16)
        c.setFillColor(TEXT_DARK)
        c.drawString(margin, y_top - 7 * mm, "REALEST")

    c.setFont(FONT_BOLD, 7.5)
    c.setFillColor(TEXT_MUTED)
    c.drawString(margin, y_top - 17 * mm, "48-HOUR DEAL SCREEN")

    c.setFont(FONT_BOLD, 11.5)
    c.setFillColor(TEXT_DARK)
    c.drawString(margin + 46 * mm, y_top - 7 * mm, PROJECT_NAME)
    c.setFont(FONT_REG, 8)
    c.setFillColor(TEXT_MUTED)
    c.drawString(margin + 46 * mm, y_top - 12.5 * mm, PROJECT_META)

    badge_color = ACCENT_AMBER if VERDICT == "RENEGOTIATE" else (ACCENT_GREEN if VERDICT == "PROCEED" else ACCENT_RED)
    c.setFillColor(badge_color)
    c.roundRect(w - margin - 34 * mm, y_top - 12 * mm, 34 * mm, 9 * mm, 2, stroke=0, fill=1)
    c.setFont(FONT_BOLD, 9.5)
    c.setFillColor(colors.white)
    c.drawCentredString(w - margin - 17 * mm, y_top - 8.8 * mm, VERDICT)

    c.setStrokeColor(TEXT_DARK)
    c.setLineWidth(1.2)
    c.line(margin, y_top - 21 * mm, w - margin, y_top - 21 * mm)

    # 2. 4-Metric KPI Strip
    kpi_y = y_top - 48 * mm
    gap = 3 * mm
    card_w = (usable_w - 3 * gap) / 4
    card_h = 22 * mm
    gap_pct = (ASKING_BENCHMARK - data["igr_rate"]) / ASKING_BENCHMARK * 100

    draw_kpi_card(c, margin, kpi_y, card_w, card_h, "CONSTRUCTION BREAKEVEN",
                  f"{CURR}{data['breakeven']:,.0f}/sf", "Excludes sunk land cost")
    draw_kpi_card(c, margin + (card_w + gap), kpi_y, card_w, card_h, "IGR CLEARING RATE",
                  f"{CURR}{data['igr_rate']:,.0f}/sf", f"{gap_pct:.1f}% below asking", ACCENT_RED)
    draw_kpi_card(c, margin + 2 * (card_w + gap), kpi_y, card_w, card_h, "GO-FORWARD XNPV (15%)",
                  f"{CURR}{data['xnpv']:,.2f} Cr", f"{data['margin']*100:.1f}% gross surplus", ACCENT_GREEN)
    draw_kpi_card(c, margin + 3 * (card_w + gap), kpi_y, card_w, card_h, "SELL-OUT HORIZON",
                  f"{data['horizon']} Months", "450 unsold @ 10 units/mo")

    # 3. Deal Snapshot & Cost Structure (Dynamic Height)
    sec3_y = kpi_y - 10 * mm
    draw_section_title(c, margin, sec3_y, "1. Deal Snapshot & Completion Cost Outlay")

    left_data = [
        ["PROJECT BASELINE", "METRIC"],
        ["Land Area (Group Housing)", "9,496 sq.m."],
        ["Sanctioned BUA (2 Wings)", "52,372 sq.m."],
        ["Free-Sale RERA Carpet", f"{data['carpet']:,.0f} sq.ft."],
        ["Total Inventory", "632 (436 2B, 196 3B)"],
        ["Opening Unsold Inventory", "450 Units (71% Rem.)"],
    ]
    right_data = [
        ["COMPLETION COST HEAD", f"OUTLAY ({CURR} Cr)"],
        ["Civil, MEP & Allied Works", f"{CURR}{data['civil_cost']:,.2f} Cr"],
        ["Internal & External Dev.", f"{CURR}{data['dev_cost']:,.2f} Cr"],
        ["10% Cost Contingency Reserve", f"{CURR}{data['contingency']:,.2f} Cr"],
        ["Breakeven Cost / RERA Carpet", f"{CURR}{data['breakeven']:,.0f} / sq.ft."],
        ["TOTAL ADJUSTED COST", f"{CURR}{data['total_cost']:,.2f} Cr"],
    ]

    col_w_half = (usable_w - 4 * mm) / 2
    t_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTNAME", (0, 1), (0, -1), FONT_REG),
        ("FONTNAME", (1, 1), (1, -1), FONT_NUM),
        ("FONTSIZE", (0, 1), (-1, -1), 8.2),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [CARD_BG, ROW_ALT]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ])

    t_left = Table(left_data, colWidths=[col_w_half * 0.52, col_w_half * 0.48])
    t_left.setStyle(t_style)
    _, th_l = t_left.wrapOn(c, col_w_half, 100 * mm)
    t_left.drawOn(c, margin, sec3_y - 6 * mm - th_l)

    t_right = Table(right_data, colWidths=[col_w_half * 0.62, col_w_half * 0.38])
    r_style = TableStyle(t_style.getCommands() + [
        ("FONTNAME", (0, 5), (-1, 5), FONT_BOLD),
        ("BACKGROUND", (0, 5), (-1, 5), colors.HexColor("#E5E7EB")),
    ])
    t_right.setStyle(r_style)
    _, th_r = t_right.wrapOn(c, col_w_half, 100 * mm)
    t_right.drawOn(c, margin + col_w_half + 4 * mm, sec3_y - 6 * mm - th_r)

    # 4. Stress-Test Matrix (Dynamic Height)
    sec4_y = sec3_y - 6 * mm - max(th_l, th_r) - 10 * mm
    draw_section_title(c, margin, sec4_y, "2. Sensitivity & Downside Stress-Test (Discount Rate: 15%)")

    stress_data = [
        ["SCENARIO", "PRICE ADJUSTMENT", "ABSORPTION VELOCITY", f"GO-FORWARD XNPV ({CURR} Cr)", "RISK SIGNAL"],
        ["Bear Case (Downside)", "-10% vs Base", "5 units / month", f"{CURR}{data['bear_xnpv']:,.2f} Cr", "Cash-Flow Tight"],
        ["Base Case (Underwritten)", "0% (Current)", "10 units / month", f"{CURR}{data['base_xnpv']:,.2f} Cr", "Baseline Viable"],
        ["Bull Case (Upside)", "+10% vs Base", "15 units / month", f"{CURR}{data['bull_xnpv']:,.2f} Cr", "Strong Surplus"],
    ]
    t_stress = Table(stress_data, colWidths=[usable_w*0.24, usable_w*0.18, usable_w*0.20, usable_w*0.22, usable_w*0.16])
    t_stress.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTNAME", (0, 1), (-1, -1), FONT_REG),
        ("FONTNAME", (3, 1), (3, -1), FONT_NUM_B),
        ("FONTSIZE", (0, 1), (-1, -1), 8.5),
        ("ALIGN", (1, 0), (3, -1), "RIGHT"),
        ("ALIGN", (4, 0), (4, -1), "CENTER"),
        ("BACKGROUND", (0, 1), (-1, 1), CARD_BG),
        ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#EEF2F6")),
        ("FONTNAME", (0, 2), (0, 2), FONT_BOLD),
        ("BACKGROUND", (0, 3), (-1, 3), CARD_BG),
        ("TEXTCOLOR", (3, 1), (3, 1), ACCENT_RED),
        ("TEXTCOLOR", (3, 3), (3, 3), ACCENT_GREEN),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    _, th_s = t_stress.wrapOn(c, usable_w, 60 * mm)
    t_stress.drawOn(c, margin, sec4_y - 6 * mm - th_s)

    # 5. Verdict Rationale Box (Dynamic Position)
    sec5_y = sec4_y - 6 * mm - th_s - 10 * mm
    draw_section_title(c, margin, sec5_y, f"3. Investment Committee Verdict: {VERDICT}")

    box_h = 52 * mm
    box_y = sec5_y - 6 * mm - box_h
    c.setFillColor(CARD_BG)
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(0.6)
    c.rect(margin, box_y, usable_w, box_h, stroke=1, fill=1)
    c.setFillColor(badge_color)
    c.rect(margin, box_y, 2.5 * mm, box_h, stroke=0, fill=1)

    p_style = ParagraphStyle("Body", fontName=FONT_REG, fontSize=8.8, leading=13, textColor=TEXT_DARK)
    bullets = [
        f"<b>1. {gap_pct:.1f}% Pricing Reality Gap:</b> Portal asking prices in Nahur / Mulund West average {CURR}{ASKING_BENCHMARK:,}/sq.ft., but verified Nov 2026 IGR closings clear at a <b>{CURR}{data['igr_rate']:,.0f}/sq.ft. median</b>. Underwriting on asking prices inflates projected revenue by ~21%.",
        f"<b>2. Unverified Debt &amp; Land Cost:</b> MahaRERA Form 2 discloses {CURR}{data['total_cost']:,.2f} Cr in construction/reserve costs and a {CURR}150 Cr Kotak Mahindra Bank charge, but excludes actual drawn debt balance and historical land acquisition cost.",
        f"<b>3. Actionable Lever:</b> Re-underwrite revenue strictly at <b>{CURR}{data['igr_rate']:,.0f}/sq.ft.</b> and obtain the latest lender NOC / principal outstanding statement before committing capital or signing a sales mandate."
    ]
    curr_y = box_y + box_h - 6 * mm
    for b in bullets:
        p = Paragraph(b, p_style)
        _, ph = p.wrap(usable_w - 10 * mm, 30 * mm)
        p.drawOn(c, margin + 6 * mm, curr_y - ph)
        curr_y -= (ph + 4 * mm)

    draw_footer(c, w, 1)
    c.showPage()

    # ---------------- PAGE 2 ----------------
    c.setFillColor(BG_LIGHT)
    c.rect(0, 0, w, h, stroke=0, fill=1)

    c.setFont(FONT_BOLD, 10)
    c.setFillColor(TEXT_DARK)
    c.drawString(margin, h - 16 * mm, f"REALEST  |  {PROJECT_NAME}")
    c.setFont(FONT_REG, 8)
    c.setFillColor(TEXT_MUTED)
    c.drawRightString(w - margin, h - 16 * mm, "VERIFIED IGR COMPS & DILIGENCE")
    c.setStrokeColor(TEXT_DARK)
    c.setLineWidth(1)
    c.line(margin, h - 19 * mm, w - margin, h - 19 * mm)

    # Section 4: Verified IGR Comps Table (Dynamic Height)
    p2_y = h - 30 * mm
    draw_section_title(c, margin, p2_y, "4. Verified Micro-Market IGR Transactions (2 BHK Benchmark)")

    comp_rows = [["PROJECT NAME", "DIST (KM)", "CONFIG", "CARPET (SF)", f"IGR RATE ({CURR}/SF)", "PERIOD"]]
    for r in data["comps"]:
        proj = str(r[0])
        dist = f"{r[1]:.1f}" if isinstance(r[1], (int, float)) else str(r[1] or "—")
        cfg = str(r[2] or "—")
        area = f"{float(r[3]):,.0f}" if isinstance(r[3], (int, float)) else str(r[3] or "—")
        rate = f"{CURR}{float(r[4]):,.0f}" if isinstance(r[4], (int, float)) else str(r[4] or "—")
        period = format_period(r[5])
        comp_rows.append([proj, dist, cfg, area, rate, period])

    t_comps = Table(comp_rows, colWidths=[usable_w*0.33, usable_w*0.11, usable_w*0.11, usable_w*0.14, usable_w*0.17, usable_w*0.14])
    t_comps.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTNAME", (0, 1), (-1, -2), FONT_REG),
        ("FONTNAME", (3, 1), (4, -1), FONT_NUM),
        ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E5E7EB")),
        ("FONTSIZE", (0, 1), (-1, -1), 8.5),
        ("ALIGN", (1, 0), (4, -1), "RIGHT"),
        ("ALIGN", (5, 0), (5, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [CARD_BG, ROW_ALT]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    _, th_c = t_comps.wrapOn(c, usable_w, 80 * mm)
    t_comps.drawOn(c, margin, p2_y - 6 * mm - th_c)

    # Section 5: Key Diligence Red Flags (Dynamic Position)
    p2_sec2 = p2_y - 6 * mm - th_c - 12 * mm
    draw_section_title(c, margin, p2_sec2, "5. Key Underwriting Risks & Missing Diligence")

    risks = [
        f"<b>• Debt Waterfall Opacity:</b> MahaRERA records show a registered charge of {CURR}150 Cr with Kotak Mahindra Bank. Without the current principal balance, interest rate, and escrow sweep ratio, true equity IRR cannot be finalized.",
        f"<b>• Absorption Velocity Risk:</b> Base case assumes 10 units/month across 450 unsold units (45-month sell-out). If velocity drops to 5 units/month alongside a 10% price cut, Go-Forward XNPV compresses by 78.6% to {CURR}94.97 Cr.",
        f"<b>• Sunk Cost Exclusion:</b> The {CURR}8,902/sq.ft. breakeven reflects go-forward construction + 10% contingency only. Historical land cost and FSI/fungible premiums paid to BMC must be layered in for full project IRR."
    ]
    ry = p2_sec2 - 7 * mm
    for r_txt in risks:
        p = Paragraph(r_txt, p_style)
        _, ph = p.wrap(usable_w, 30 * mm)
        p.drawOn(c, margin, ry - ph)
        ry -= (ph + 4 * mm)

    # Section 6: Next Step / Full Audit Upsell Box
    up_y = ry - 36 * mm
    c.setFillColor(HEADER_BG)
    c.roundRect(margin, up_y, usable_w, 28 * mm, 2, stroke=0, fill=1)
    c.setFont(FONT_BOLD, 9.5)
    c.setFillColor(colors.white)
    c.drawString(margin + 5 * mm, up_y + 20 * mm, "NEXT STEP: 72-HOUR FULL FEASIBILITY & DEBT STRUCTURING AUDIT")
    c.setFont(FONT_REG, 8.2)
    c.setFillColor(colors.HexColor("#D1D5DB"))
    c.drawString(margin + 5 * mm, up_y + 13 * mm, "Need full monthly cash-flow modeling, Kotak debt waterfall, BMC FSI/premium verification, and")
    c.drawString(margin + 5 * mm, up_y + 8 * mm, "landowner JV/redevelopment structuring? Upgrade this screen to a Full Audit (credit 100% of screen fee).")

    # Disclaimer
    disc_style = ParagraphStyle("Disc", fontName=FONT_REG, fontSize=7, leading=9.5, textColor=TEXT_MUTED)
    disc_text = (
        "<b>Methodology &amp; Disclaimer:</b> Prepared by REALEST using MahaRERA disclosures (P51800055779) and "
        "verified IGR Maharashtra registered transaction records (May–Nov 2026). This 48-Hour Deal Screen is an "
        "indicative preliminary underwriting memo and does not constitute legal, tax, or investment advice."
    )
    p_disc = Paragraph(disc_text, disc_style)
    _, dh = p_disc.wrap(usable_w, 20 * mm)
    p_disc.drawOn(c, margin, 18 * mm)

    draw_footer(c, w, 2)
    c.save()
    print(f"SUCCESS: Generated {OUTPUT_PDF}")

if __name__ == "__main__":
    model_data = load_data(EXCEL_PATH)
    build_pdf(model_data)