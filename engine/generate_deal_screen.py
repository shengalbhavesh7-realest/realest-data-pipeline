import argparse
import html
import os
import re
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
# PATHS & UNICODE CONSTANTS (Notepad-safe)
# ==========================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(SCRIPT_DIR, "Realest OG logo.jpg")

RUPEE = "\u20b9"
EM_DASH = "\u2014"
BULLET = "\u2022"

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
# FONT SETUP
# ==========================================
def register_fonts():
    win_fonts = "C:/Windows/Fonts"
    try:
        pdfmetrics.registerFont(TTFont("Sans", os.path.join(win_fonts, "segoeui.ttf")))
        pdfmetrics.registerFont(TTFont("Sans-Bold", os.path.join(win_fonts, "segoeuib.ttf")))
        return "Sans", "Sans-Bold", "Sans", "Sans-Bold", RUPEE
    except Exception:
        return "Helvetica", "Helvetica-Bold", "Courier", "Courier-Bold", "Rs. "


FONT_REG, FONT_BOLD, FONT_NUM, FONT_NUM_B, CURR = register_fonts()


# ==========================================
# HELPERS
# ==========================================
def esc(val):
    return html.escape(str(val or ""))


def fmt_cr(val):
    return f"{val:,.0f}" if float(val).is_integer() else f"{val:,.2f}"


def format_period(val):
    if isinstance(val, datetime):
        return val.strftime("%b %Y")
    if val is None or str(val).strip() == "":
        return EM_DASH
    return str(val).strip()


def make_slug(project_name):
    short = re.split(r"[\u2014\u2013\-|]", str(project_name))[0].strip()
    slug = re.sub(r"[^A-Za-z0-9]+", "_", short).strip("_")
    return slug or "Project"


def verdict_color(label):
    up = str(label).upper()
    if any(k in up for k in ("PROCEED", "FAIR ENTRY", "FAIRLY PRICED", "BANKABLE")):
        return ACCENT_GREEN
    if any(k in up for k in ("WALK AWAY", "HIGH EXECUTION", "SEVERE STALL", "UNVIABLE")):
        return ACCENT_RED
    return ACCENT_AMBER


# ==========================================
# LOAD EXCEL DATA (META + PDF_OUT + COMPS)
# ==========================================
def load_data(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    if "META" not in wb.sheetnames:
        raise ValueError("Missing 'META' tab in Excel file. Run engine\\add_meta_tab.py first.")

    ws_meta = wb["META"]
    ws_out = wb["PDF_OUT"]
    ws_comps = wb["Raw Comps"]

    meta = {}
    for row in ws_meta.iter_rows(min_row=2, values_only=True):
        if row and row[0] is not None:
            meta[str(row[0]).strip()] = row[1]

    asking = float(meta.get("asking_benchmark") or 0)
    igr_rate = float(ws_out["B5"].value or 0)
    base_xnpv = float(ws_out["B18"].value or 0)
    bear_xnpv = float(ws_out["B17"].value or 0)

    gap_pct = ((asking - igr_rate) / asking * 100) if asking > 0 else 0.0
    spread_psf = asking - igr_rate
    bear_drop_pct = ((base_xnpv - bear_xnpv) / base_xnpv * 100) if base_xnpv else 0.0

    data = {
        # Metadata
        "project_name": str(meta.get("project_name") or "Unnamed Project"),
        "locality": str(meta.get("locality") or "Mumbai"),
        "rera_id": str(meta.get("rera_id") or "N/A"),
        "valuation_date": str(meta.get("valuation_date") or datetime.now().strftime("%b %Y")),
        "comps_window": str(meta.get("comps_window") or "Recent 6M"),
        "verdict": str(meta.get("verdict") or "RENEGOTIATE").upper(),
        "asking_benchmark": asking,
        "benchmark_config": str(meta.get("benchmark_config") or "2 BHK"),
        "land_area": str(meta.get("land_area") or EM_DASH),
        "sanctioned_bua": str(meta.get("sanctioned_bua") or EM_DASH),
        "total_inventory": str(meta.get("total_inventory") or EM_DASH),
        "unsold_inventory": str(meta.get("unsold_inventory") or EM_DASH),
        "unsold_count": int(meta.get("unsold_count") or 0),
        "bear_velocity": int(meta.get("bear_velocity") or 5),
        "base_velocity": int(meta.get("base_velocity") or 10),
        "bull_velocity": int(meta.get("bull_velocity") or 15),
        "lender_name": str(meta.get("lender_name") or "Undisclosed Lender"),
        "lender_charge_cr": float(meta.get("lender_charge_cr") or 0),
        # Deterministic Model Outputs
        "carpet": float(ws_out["B2"].value or 0),
        "adj_cost": float(ws_out["B3"].value or 0),
        "breakeven": float(ws_out["B4"].value or 0),
        "igr_rate": igr_rate,
        "margin": float(ws_out["B6"].value or 0),
        "xnpv": float(ws_out["B7"].value or 0),
        "horizon": int(ws_out["B8"].value or 0),
        "civil_cost": float(ws_out["B11"].value or 0),
        "dev_cost": float(ws_out["B12"].value or 0),
        "contingency": float(ws_out["B13"].value or 0),
        "total_cost": float(ws_out["B14"].value or 0),
        "bear_xnpv": bear_xnpv,
        "base_xnpv": base_xnpv,
        "bull_xnpv": float(ws_out["B19"].value or 0),
        # Derived Metrics
        "gap_pct": gap_pct,
        "spread_psf": spread_psf,
        "bear_drop_pct": bear_drop_pct,
        "comps": [],
    }

    for row in ws_comps.iter_rows(min_row=2, max_row=15, values_only=True):
        if row and row[0]:
            data["comps"].append(row)

    return data


# ==========================================
# SHARED DRAWING HELPERS
# ==========================================
def draw_footer(c, width, page_num, total_pages):
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(0.5)
    c.line(12 * mm, 14 * mm, width - 12 * mm, 14 * mm)
    c.setFont(FONT_REG, 7.5)
    c.setFillColor(TEXT_MUTED)
    c.drawString(12 * mm, 9 * mm, "REALEST  |  Institutional Real Estate Underwriting  |  Confidential")
    c.drawRightString(width - 12 * mm, 9 * mm, f"Page {page_num} of {total_pages}")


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

    val_size = 13.0 if len(value) <= 13 else 11.2
    c.setFont(FONT_NUM_B, val_size)
    c.setFillColor(val_color)
    c.drawString(x + 3 * mm, y + h - 13 * mm, value)

    c.setFont(FONT_REG, 7.1)
    c.setFillColor(TEXT_MUTED)
    c.drawString(x + 3 * mm, y + 3.5 * mm, subtext)


def draw_header(c, w, h, margin, report_tag, data, badge_label):
    y_top = h - 12 * mm
    if os.path.exists(LOGO_PATH):
        c.drawImage(LOGO_PATH, margin, y_top - 13 * mm, width=34 * mm, height=13 * mm,
                    preserveAspectRatio=True, mask="auto")
    else:
        c.setFont(FONT_BOLD, 16)
        c.setFillColor(TEXT_DARK)
        c.drawString(margin, y_top - 7 * mm, "REALEST")

    c.setFont(FONT_BOLD, 7.2)
    c.setFillColor(TEXT_MUTED)
    c.drawString(margin, y_top - 17 * mm, report_tag.upper())

    c.setFont(FONT_BOLD, 11)
    c.setFillColor(TEXT_DARK)
    c.drawString(margin + 39 * mm, y_top - 7 * mm, data["project_name"])

    meta_line = f"MahaRERA: {data['rera_id']}  |  Valuation Date: {data['valuation_date']}"
    c.setFont(FONT_REG, 7.8)
    c.setFillColor(TEXT_MUTED)
    c.drawString(margin + 39 * mm, y_top - 12.5 * mm, meta_line)

    badge_w = 43 * mm
    b_color = verdict_color(badge_label)
    c.setFillColor(b_color)
    c.roundRect(w - margin - badge_w, y_top - 12 * mm, badge_w, 9 * mm, 2, stroke=0, fill=1)
    badge_font = 8.0 if len(badge_label) > 13 else 9.2
    c.setFont(FONT_BOLD, badge_font)
    c.setFillColor(colors.white)
    c.drawCentredString(w - margin - badge_w / 2, y_top - 8.7 * mm, badge_label)

    c.setStrokeColor(TEXT_DARK)
    c.setLineWidth(1.2)
    c.line(margin, y_top - 21 * mm, w - margin, y_top - 21 * mm)
    return y_top, b_color


def draw_comps_table(c, margin, start_y, usable_w, data):
    comp_rows = [["PROJECT NAME", "DIST (KM)", "CONFIG", "CARPET (SF)", f"IGR RATE ({CURR}/SF)", "PERIOD"]]
    for r in data["comps"]:
        proj = str(r[0])
        dist = f"{r[1]:.1f}" if isinstance(r[1], (int, float)) else str(r[1] or EM_DASH)
        cfg = str(r[2] or EM_DASH)
        area = f"{float(r[3]):,.0f}" if isinstance(r[3], (int, float)) else str(r[3] or EM_DASH)
        rate = f"{CURR}{float(r[4]):,.0f}" if isinstance(r[4], (int, float)) else str(r[4] or EM_DASH)
        period = format_period(r[5])
        comp_rows.append([proj, dist, cfg, area, rate, period])

    t_comps = Table(
        comp_rows,
        colWidths=[usable_w * 0.33, usable_w * 0.11, usable_w * 0.11, usable_w * 0.14, usable_w * 0.17, usable_w * 0.14],
    )
    t_comps.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTNAME", (0, 1), (-1, -2), FONT_REG),
        ("FONTNAME", (3, 1), (4, -1), FONT_NUM),
        ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E5E7EB")),
        ("FONTSIZE", (0, 1), (-1, -1), 8.4),
        ("ALIGN", (1, 0), (4, -1), "RIGHT"),
        ("ALIGN", (5, 0), (5, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [CARD_BG, ROW_ALT]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    _, th = t_comps.wrapOn(c, usable_w, 120 * mm)
    t_comps.drawOn(c, margin, start_y - th)
    return th


def draw_cta_box(c, margin, y_bottom, usable_w, headline, line1, line2):
    c.setFillColor(HEADER_BG)
    c.roundRect(margin, y_bottom, usable_w, 27 * mm, 2, stroke=0, fill=1)
    c.setFont(FONT_BOLD, 9.2)
    c.setFillColor(colors.white)
    c.drawString(margin + 5 * mm, y_bottom + 19 * mm, headline)
    c.setFont(FONT_REG, 8.1)
    c.setFillColor(colors.HexColor("#D1D5DB"))
    c.drawString(margin + 5 * mm, y_bottom + 12 * mm, line1)
    c.drawString(margin + 5 * mm, y_bottom + 7 * mm, line2)


def draw_disclaimer(c, margin, usable_w, data, doc_label):
    disc_style = ParagraphStyle("Disc", fontName=FONT_REG, fontSize=7, leading=9.5, textColor=TEXT_MUTED)
    disc_text = (
        f"<b>Methodology &amp; Disclaimer:</b> Prepared by REALEST using MahaRERA disclosures ({esc(data['rera_id'])}) "
        f"and verified IGR Maharashtra registered transaction records ({esc(data['comps_window'])}). "
        f"This {esc(doc_label)} is an indicative underwriting memo and does not constitute legal, tax, or investment advice."
    )
    p_disc = Paragraph(disc_text, disc_style)
    p_disc.wrap(usable_w, 20 * mm)
    p_disc.drawOn(c, margin, 18 * mm)


# ==========================================
# MODE 1: PRICING_BRIEF (1 PAGE)
# ==========================================
def build_pricing_brief(data, out_path, verdict_override=None):
    c = canvas.Canvas(out_path, pagesize=A4)
    w, h = A4
    margin = 12 * mm
    usable_w = w - 2 * margin

    if verdict_override:
        badge = verdict_override.upper()
    elif data["gap_pct"] <= 5:
        badge = "FAIRLY PRICED"
    elif data["gap_pct"] <= 15:
        badge = "OVERPRICED VS IGR"
    else:
        badge = "SEVERE STALL RISK"

    c.setFillColor(BG_LIGHT)
    c.rect(0, 0, w, h, stroke=0, fill=1)

    y_top, b_color = draw_header(c, w, h, margin, "IGR PRICING REALITY BRIEF", data, badge)

    # 3-Card KPI Strip
    kpi_y = y_top - 48 * mm
    gap = 4 * mm
    card_w = (usable_w - 2 * gap) / 3
    card_h = 22 * mm

    draw_kpi_card(
        c, margin, kpi_y, card_w, card_h,
        "PORTAL ASKING BENCHMARK",
        f"{CURR}{data['asking_benchmark']:,.0f}/sf",
        f"{data['locality']} asking average",
    )
    draw_kpi_card(
        c, margin + (card_w + gap), kpi_y, card_w, card_h,
        "VERIFIED IGR CLEARING MEDIAN",
        f"{CURR}{data['igr_rate']:,.0f}/sf",
        f"{data['benchmark_config']} registered ({data['comps_window']})",
        ACCENT_GREEN if data["gap_pct"] <= 5 else ACCENT_AMBER,
    )
    draw_kpi_card(
        c, margin + 2 * (card_w + gap), kpi_y, card_w, card_h,
        "OVERPRICING REALITY GAP",
        f"{data['gap_pct']:.1f}%",
        f"{CURR}{data['spread_psf']:,.0f}/sf spread above IGR",
        b_color,
    )

    # Section 1: Verified IGR Comps
    sec1_y = kpi_y - 10 * mm
    draw_section_title(c, margin, sec1_y, f"1. Verified Micro-Market IGR Transactions ({data['benchmark_config']} Benchmark)")
    th_c = draw_comps_table(c, margin, sec1_y - 6 * mm, usable_w, data)

    # Section 2: Channel Partner Takeaways
    sec2_y = sec1_y - 6 * mm - th_c - 12 * mm
    draw_section_title(c, margin, sec2_y, "2. Channel Partner & Mandate Negotiation Takeaways")

    box_h = 58 * mm
    box_y = sec2_y - 6 * mm - box_h
    c.setFillColor(CARD_BG)
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(0.6)
    c.rect(margin, box_y, usable_w, box_h, stroke=1, fill=1)
    c.setFillColor(b_color)
    c.rect(margin, box_y, 2.5 * mm, box_h, stroke=0, fill=1)

    p_style = ParagraphStyle("Body", fontName=FONT_REG, fontSize=8.8, leading=13, textColor=TEXT_DARK)
    bullets = [
        f"<b>1. Clearing-Price Reality Gap ({data['gap_pct']:.1f}%):</b> Portal asking rates in {esc(data['locality'])} average "
        f"{CURR}{data['asking_benchmark']:,.0f}/sq.ft., whereas verified {esc(data['comps_window'])} IGR deeds clear at a "
        f"<b>{CURR}{data['igr_rate']:,.0f}/sq.ft. median</b> ({CURR}{data['spread_psf']:,.0f}/sq.ft. discount to asking).",
        f"<b>2. Unsold Inventory &amp; Velocity Pressure:</b> Project holds <b>{esc(data['unsold_inventory'])}</b> unsold inventory. "
        f"At {data['base_velocity']} units/month, sell-out takes <b>{data['horizon']} months</b>; pushing prices above verified IGR comps "
        f"directly stalls site-visit conversions.",
        f"<b>3. Closing Leverage for Sales Teams:</b> Use this registered IGR table to push back on rigid developer rate cards, "
        f"request floor-rise waivers or subvention schemes, and anchor buyer expectations before site visits.",
    ]
    curr_y = box_y + box_h - 6 * mm
    for b in bullets:
        p = Paragraph(b, p_style)
        _, ph = p.wrap(usable_w - 10 * mm, 30 * mm)
        p.drawOn(c, margin + 6 * mm, curr_y - ph)
        curr_y -= (ph + 4.5 * mm)

    # Section 3: Upgrade CTA
    cta_y = max(36 * mm, box_y - 36 * mm)
    draw_cta_box(
        c, margin, cta_y, usable_w,
        "NEXT STEP: 48-HOUR RESIDENTIAL DEAL SCREEN & SOLVENCY AUDIT",
        "Need construction breakeven per sq.ft., Bear/Base/Bull 15% XNPV stress-tests, and registered lender",
        "charge risk before signing a mandate? Upgrade within 30 days and credit 100% of this brief fee.",
    )

    draw_disclaimer(c, margin, usable_w, data, "IGR Pricing Reality Brief")
    draw_footer(c, w, 1, 1)
    c.save()
    print(f"SUCCESS [PRICING_BRIEF]: {out_path}")


# ==========================================
# MODE 2 & 3: DEAL_SCREEN & BUYER_AUDIT (2 PAGES)
# ==========================================
def build_two_page_report(data, out_path, mode="DEAL_SCREEN", verdict_override=None):
    c = canvas.Canvas(out_path, pagesize=A4)
    w, h = A4
    margin = 12 * mm
    usable_w = w - 2 * margin
    is_buyer = (mode == "BUYER_AUDIT")

    if verdict_override:
        badge = verdict_override.upper()
    elif is_buyer:
        buyer_map = {
            "PROCEED": "FAIR ENTRY",
            "RENEGOTIATE": "NEGOTIATE DISCOUNT",
            "WALK AWAY": "HIGH EXECUTION RISK",
        }
        badge = buyer_map.get(data["verdict"], "NEGOTIATE DISCOUNT")
    else:
        badge = data["verdict"]

    report_tag = "SOLVENCY & FAIR-VALUE AUDIT" if is_buyer else "48-HOUR DEAL SCREEN"

    # ---------------- PAGE 1 ----------------
    c.setFillColor(BG_LIGHT)
    c.rect(0, 0, w, h, stroke=0, fill=1)

    y_top, b_color = draw_header(c, w, h, margin, report_tag, data, badge)

    # 4-Metric KPI Strip
    kpi_y = y_top - 48 * mm
    gap = 3 * mm
    card_w = (usable_w - 3 * gap) / 4
    card_h = 22 * mm

    if is_buyer:
        draw_kpi_card(
            c, margin, kpi_y, card_w, card_h,
            "FAIR IGR ENTRY RATE",
            f"{CURR}{data['igr_rate']:,.0f}/sf",
            f"{data['gap_pct']:.1f}% below portal asking",
            ACCENT_RED if data["gap_pct"] > 10 else ACCENT_GREEN,
        )
        draw_kpi_card(
            c, margin + (card_w + gap), kpi_y, card_w, card_h,
            "CONSTRUCTION BREAKEVEN",
            f"{CURR}{data['breakeven']:,.0f}/sf",
            "Go-forward cost per RERA sf",
        )
        draw_kpi_card(
            c, margin + 2 * (card_w + gap), kpi_y, card_w, card_h,
            "REGISTERED LENDER CHARGE",
            f"{CURR}{fmt_cr(data['lender_charge_cr'])} Cr",
            data["lender_name"][:24],
            ACCENT_AMBER,
        )
        draw_kpi_card(
            c, margin + 3 * (card_w + gap), kpi_y, card_w, card_h,
            "UNSOLD OVERHANG",
            f"{data['unsold_count']} Units",
            f"{data['horizon']} mos @ {data['base_velocity']} units/mo",
        )
    else:
        draw_kpi_card(
            c, margin, kpi_y, card_w, card_h,
            "CONSTRUCTION BREAKEVEN",
            f"{CURR}{data['breakeven']:,.0f}/sf",
            "Excludes sunk land cost",
        )
        draw_kpi_card(
            c, margin + (card_w + gap), kpi_y, card_w, card_h,
            "IGR CLEARING RATE",
            f"{CURR}{data['igr_rate']:,.0f}/sf",
            f"{data['gap_pct']:.1f}% below asking",
            ACCENT_RED if data["gap_pct"] > 10 else ACCENT_AMBER,
        )
        draw_kpi_card(
            c, margin + 2 * (card_w + gap), kpi_y, card_w, card_h,
            "GO-FORWARD XNPV (15%)",
            f"{CURR}{data['xnpv']:,.2f} Cr",
            f"{data['margin'] * 100:.1f}% gross surplus",
            ACCENT_GREEN if data["xnpv"] > 0 else ACCENT_RED,
        )
        draw_kpi_card(
            c, margin + 3 * (card_w + gap), kpi_y, card_w, card_h,
            "SELL-OUT HORIZON",
            f"{data['horizon']} Months",
            f"{data['unsold_count']} unsold @ {data['base_velocity']} units/mo",
        )

    # Section 1: Deal Snapshot & Cost Structure
    sec3_y = kpi_y - 10 * mm
    s1_title = "1. Project Solvency Snapshot & Completion Outlay" if is_buyer else "1. Deal Snapshot & Completion Cost Outlay"
    draw_section_title(c, margin, sec3_y, s1_title)

    left_data = [
        ["PROJECT BASELINE", "METRIC"],
        ["Land Area (Group Housing)", data["land_area"]],
        ["Sanctioned BUA", data["sanctioned_bua"]],
        ["Free-Sale RERA Carpet", f"{data['carpet']:,.0f} sq.ft."],
        ["Total Inventory", data["total_inventory"]],
        ["Opening Unsold Inventory", data["unsold_inventory"]],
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

    # Section 2: Stress-Test Matrix
    sec4_y = sec3_y - 6 * mm - max(th_l, th_r) - 10 * mm
    s2_title = (
        "2. Developer Cash-Flow Cushion Stress-Test (Discount Rate: 15%)"
        if is_buyer else
        "2. Sensitivity & Downside Stress-Test (Discount Rate: 15%)"
    )
    draw_section_title(c, margin, sec4_y, s2_title)

    stress_data = [
        ["SCENARIO", "PRICE ADJUSTMENT", "ABSORPTION VELOCITY", f"GO-FORWARD XNPV ({CURR} Cr)", "RISK SIGNAL"],
        ["Bear Case (Downside)", "-10% vs Base", f"{data['bear_velocity']} units / month", f"{CURR}{data['bear_xnpv']:,.2f} Cr", "Cash-Flow Tight"],
        ["Base Case (Underwritten)", "0% (Current)", f"{data['base_velocity']} units / month", f"{CURR}{data['base_xnpv']:,.2f} Cr", "Baseline Viable"],
        ["Bull Case (Upside)", "+10% vs Base", f"{data['bull_velocity']} units / month", f"{CURR}{data['bull_xnpv']:,.2f} Cr", "Strong Surplus"],
    ]
    t_stress = Table(stress_data, colWidths=[usable_w * 0.24, usable_w * 0.18, usable_w * 0.20, usable_w * 0.22, usable_w * 0.16])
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

    # Section 3: Verdict Rationale Box
    sec5_y = sec4_y - 6 * mm - th_s - 10 * mm
    s3_title = f"3. Buyer Entry Verdict: {badge}" if is_buyer else f"3. Investment Committee Verdict: {badge}"
    draw_section_title(c, margin, sec5_y, s3_title)

    box_h = 52 * mm
    box_y = sec5_y - 6 * mm - box_h
    c.setFillColor(CARD_BG)
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(0.6)
    c.rect(margin, box_y, usable_w, box_h, stroke=1, fill=1)
    c.setFillColor(b_color)
    c.rect(margin, box_y, 2.5 * mm, box_h, stroke=0, fill=1)

    p_style = ParagraphStyle("Body", fontName=FONT_REG, fontSize=8.7, leading=12.8, textColor=TEXT_DARK)
    if is_buyer:
        bullets = [
            f"<b>1. Target Negotiation Entry ({data['gap_pct']:.1f}% Gap):</b> Portal asking rates in {esc(data['locality'])} average "
            f"{CURR}{data['asking_benchmark']:,.0f}/sq.ft., while verified {esc(data['valuation_date'])} IGR closings clear at "
            f"<b>{CURR}{data['igr_rate']:,.0f}/sq.ft.</b> Anchor your offer near the IGR median to avoid overpaying on entry.",
            f"<b>2. Execution &amp; Lender Charge Check:</b> MahaRERA Form 2 shows {CURR}{data['total_cost']:,.2f} Cr in go-forward "
            f"completion outlay alongside a registered {CURR}{fmt_cr(data['lender_charge_cr'])} Cr charge with {esc(data['lender_name'])}. "
            f"Request a written lender NOC before paying any booking amount beyond token.",
            f"<b>3. Unsold Stock Advantage:</b> With <b>{esc(data['unsold_inventory'])}</b> unsold units remaining, buyers hold strong "
            f"leverage to negotiate floor-rise waivers, parking inclusion, or construction-linked payment milestones.",
        ]
    else:
        bullets = [
            f"<b>1. {data['gap_pct']:.1f}% Pricing Reality Gap:</b> Portal asking prices in {esc(data['locality'])} average "
            f"{CURR}{data['asking_benchmark']:,.0f}/sq.ft., but verified {esc(data['valuation_date'])} IGR closings clear at a "
            f"<b>{CURR}{data['igr_rate']:,.0f}/sq.ft. median</b>. Underwriting on asking prices inflates projected revenue by ~{data['gap_pct']:.0f}%.",
            f"<b>2. Unverified Debt &amp; Land Cost:</b> MahaRERA Form 2 discloses {CURR}{data['total_cost']:,.2f} Cr in construction/reserve "
            f"costs and a {CURR}{fmt_cr(data['lender_charge_cr'])} Cr {esc(data['lender_name'])} charge, but excludes actual drawn debt "
            f"balance and historical land acquisition cost.",
            f"<b>3. Actionable Lever:</b> Re-underwrite revenue strictly at <b>{CURR}{data['igr_rate']:,.0f}/sq.ft.</b> and obtain the latest "
            f"lender NOC / principal outstanding statement before committing capital or signing a sales mandate.",
        ]

    curr_y = box_y + box_h - 5.5 * mm
    for b in bullets:
        p = Paragraph(b, p_style)
        _, ph = p.wrap(usable_w - 10 * mm, 30 * mm)
        p.drawOn(c, margin + 6 * mm, curr_y - ph)
        curr_y -= (ph + 4 * mm)

    draw_footer(c, w, 1, 2)
    c.showPage()

    # ---------------- PAGE 2 ----------------
    c.setFillColor(BG_LIGHT)
    c.rect(0, 0, w, h, stroke=0, fill=1)

    c.setFont(FONT_BOLD, 10)
    c.setFillColor(TEXT_DARK)
    c.drawString(margin, h - 16 * mm, f"REALEST  |  {data['project_name']}")
    c.setFont(FONT_REG, 8)
    c.setFillColor(TEXT_MUTED)
    c.drawRightString(w - margin, h - 16 * mm, "VERIFIED IGR COMPS & DILIGENCE")
    c.setStrokeColor(TEXT_DARK)
    c.setLineWidth(1)
    c.line(margin, h - 19 * mm, w - margin, h - 19 * mm)

    # Section 4: Verified IGR Comps Table
    p2_y = h - 30 * mm
    draw_section_title(c, margin, p2_y, f"4. Verified Micro-Market IGR Transactions ({data['benchmark_config']} Benchmark)")
    th_c = draw_comps_table(c, margin, p2_y - 6 * mm, usable_w, data)

    # Section 5: Key Diligence Red Flags
    p2_sec2 = p2_y - 6 * mm - th_c - 12 * mm
    s5_title = "5. Buyer Protection & Pre-Booking Diligence Flags" if is_buyer else "5. Key Underwriting Risks & Missing Diligence"
    draw_section_title(c, margin, p2_sec2, s5_title)

    risks = [
        f"<b>{BULLET} Debt Waterfall Opacity:</b> MahaRERA records show a registered charge of {CURR}{fmt_cr(data['lender_charge_cr'])} Cr "
        f"with {esc(data['lender_name'])}. Without the current principal balance, interest rate, and escrow sweep ratio, "
        f"{'project completion funding safety' if is_buyer else 'true equity IRR'} cannot be finalized.",
        f"<b>{BULLET} Absorption Velocity Risk:</b> Base case assumes {data['base_velocity']} units/month across {data['unsold_count']} "
        f"unsold units ({data['horizon']}-month sell-out). If velocity drops to {data['bear_velocity']} units/month alongside a 10% price "
        f"cut, Go-Forward XNPV compresses by {data['bear_drop_pct']:.1f}% to {CURR}{data['bear_xnpv']:,.2f} Cr.",
        f"<b>{BULLET} Sunk Cost Exclusion:</b> The {CURR}{data['breakeven']:,.0f}/sq.ft. breakeven reflects go-forward construction + 10% "
        f"contingency only. Historical land cost and FSI/fungible premiums paid to municipal authorities must be layered in for full project IRR.",
    ]
    ry = p2_sec2 - 7 * mm
    for r_txt in risks:
        p = Paragraph(r_txt, p_style)
        _, ph = p.wrap(usable_w, 30 * mm)
        p.drawOn(c, margin, ry - ph)
        ry -= (ph + 4 * mm)

    # Section 6: Next Step Upsell Box
    up_y = max(36 * mm, ry - 34 * mm)
    if is_buyer:
        draw_cta_box(
            c, margin, up_y, usable_w,
            "NEXT STEP: BULK UNIT NEGOTIATION & FULL FEASIBILITY AUDIT",
            "Evaluating multiple units or an investor subvention tranche? Upgrade to a 72-Hour Full Feasibility Audit",
            "covering monthly cash-flow solvency, lender escrow waterfalls, and all-in IRR (100% of audit fee credited).",
        )
    else:
        draw_cta_box(
            c, margin, up_y, usable_w,
            "NEXT STEP: 72-HOUR FULL FEASIBILITY & DEBT STRUCTURING AUDIT",
            f"Need full monthly cash-flow modeling, {data['lender_name']} debt waterfall, BMC FSI/premium verification,",
            "and landowner JV/redevelopment structuring? Upgrade to a Full Audit (100% of screen fee credited).",
        )

    draw_disclaimer(c, margin, usable_w, data, report_tag)
    draw_footer(c, w, 2, 2)
    c.save()
    print(f"SUCCESS [{mode}]: {out_path}")


# ==========================================
# CLI ENTRY POINT
# ==========================================
def main():
    parser = argparse.ArgumentParser(description="REALEST Modular Underwriting PDF Engine")
    parser.add_argument("--excel", required=True, help="Path to client feasibility Excel workbook")
    parser.add_argument(
        "--mode",
        default="DEAL_SCREEN",
        choices=["PRICING_BRIEF", "DEAL_SCREEN", "BUYER_AUDIT", "ALL"],
        help="Report tier to export (default: DEAL_SCREEN)",
    )
    parser.add_argument("--verdict", default=None, help="Optional override for the header verdict badge")
    parser.add_argument("--out", default=None, help="Optional custom output PDF path (single mode only)")
    args = parser.parse_args()

    data = load_data(args.excel)
    out_dir = os.path.dirname(os.path.abspath(args.excel))
    slug = make_slug(data["project_name"])

    modes = ["PRICING_BRIEF", "DEAL_SCREEN", "BUYER_AUDIT"] if args.mode == "ALL" else [args.mode]

    for m in modes:
        if args.out and len(modes) == 1:
            out_path = args.out
        else:
            out_path = os.path.join(out_dir, f"REALEST_{m}_{slug}.pdf")

        if m == "PRICING_BRIEF":
            build_pricing_brief(data, out_path, args.verdict)
        else:
            build_two_page_report(data, out_path, mode=m, verdict_override=args.verdict)


if __name__ == "__main__":
    main()