import argparse
import csv
import html
import re
from datetime import date
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def fmt_inr(val: float) -> str:
    if val >= 1e7:
        return f"Rs. {val / 1e7:.2f} Cr"
    if val >= 1e5:
        return f"Rs. {val / 1e5:.1f} L"
    return f"Rs. {val:,.0f}"


def resolve_listing_url(row: dict) -> str:
    direct_url = (row.get("listing_url") or row.get("Property URL") or row.get("url") or "").strip()
    if direct_url.startswith(("http://", "https://")):
        return direct_url

    portal = (row.get("source_portal") or "").strip().lower()
    bldg = (row.get("building_name") or "").strip()
    if portal == "magicbricks":
        match = re.search(r"#(\d+)$", bldg)
        if match:
            hex_id = f"MB{match.group(1)}".encode("ascii").hex()
            return f"https://www.magicbricks.com/propertyDetails/property-detail&id={hex_id}"
    return ""


def build_pdf(csv_path: str, out_pdf: str, max_rows: int = 12) -> None:
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))[:max_rows]
    if not rows:
        raise ValueError(f"No rows found in {csv_path}")

    micro_market = rows[0].get("micro_market", "Mumbai Micro-Market")
    benchmarks = [float(r["benchmark_ppsf"]) for r in rows if r.get("benchmark_ppsf")]
    deltas = [float(r["delta_pct"]) for r in rows if r.get("delta_pct")]
    top_bench = max(set(benchmarks), key=benchmarks.count) if benchmarks else 0.0
    best_disc = min(deltas) if deltas else 0.0

    doc = SimpleDocTemplate(
        out_pdf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=10)
    bold_cell = ParagraphStyle("BoldCell", parent=cell_style, fontName="Helvetica-Bold")
    link_style = ParagraphStyle(
        "LinkCell",
        parent=cell_style,
        fontName="Helvetica-Bold",
        fontSize=7.5,
        textColor=colors.HexColor("#1D4ED8"),
        alignment=1,
    )

    story = []

    # Institutional Masthead
    header = Table(
        [[
            Paragraph("<b>REALEST</b> | MICRO-DEAL ALERT (MDA)", ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=13, textColor=colors.white)),
            Paragraph(f"AUDIT DATE: {date.today().strftime('%d %b %Y')}", ParagraphStyle("H2", fontName="Helvetica", fontSize=8.5, textColor=colors.HexColor("#CBD5E1"), alignment=2)),
        ]],
        colWidths=[114 * mm, 60 * mm],
    )
    header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.extend([header, Spacer(1, 4 * mm)])

    # KPI Strip
    kpi = Table(
        [
            ["MICRO-MARKET", "OUTLIERS ISOLATED", "PRIMARY CARPET MEDIAN", "MAX DISCOUNT SPREAD"],
            [micro_market.upper(), f"{len(rows)} LISTINGS", f"Rs. {top_bench:,.0f} / sqft", f"{best_disc:.1f}% vs. Median"],
        ],
        colWidths=[46 * mm, 38 * mm, 48 * mm, 42 * mm],
    )
    kpi.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 7),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#475569")),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (-1, 1), 9.5),
        ("TEXTCOLOR", (0, 1), (2, 1), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (3, 1), (3, 1), colors.HexColor("#065F46")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([kpi, Spacer(1, 5 * mm)])

    # Main Outlier Table (Total width = 174mm)
    table_data = [[
        "Building / Project", "Config", "Carpet\n(sqft)", "Asking\nPrice", "Ask\nPPSF", "Median\nPPSF", "Spread", "Link"
    ]]
    for r in rows:
        bldg = (r.get("building_name") or "Unlisted Project").strip()
        cfg = (r.get("config_type") or "-").strip()
        area = f"{float(r['carpet_area_sqft']):,.0f}" if r.get("carpet_area_sqft") else "-"
        ask = fmt_inr(float(r["asking_price"])) if r.get("asking_price") else "-"
        ppsf = f"{float(r['price_per_sqft']):,.0f}" if r.get("price_per_sqft") else "-"
        bench = f"{float(r['benchmark_ppsf']):,.0f}" if r.get("benchmark_ppsf") else "-"
        delta = f"{float(r['delta_pct']):.1f}%" if r.get("delta_pct") else "-"

        url = resolve_listing_url(r)
        link_cell = (
            Paragraph(f'<a href="{html.escape(url, quote=True)}"><u>Open</u></a>', link_style)
            if url
            else "-"
        )

        table_data.append([
            Paragraph(bldg, bold_cell),
            Paragraph(cfg, cell_style),
            area,
            ask,
            ppsf,
            bench,
            delta,
            link_cell,
        ])

    tbl = Table(
        table_data,
        colWidths=[45 * mm, 15 * mm, 16 * mm, 23 * mm, 20 * mm, 21 * mm, 21 * mm, 13 * mm],
        repeatRows=1,
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 7.5),
        ("ALIGN", (2, 0), (6, -1), "RIGHT"),
        ("ALIGN", (0, 0), (1, -1), "LEFT"),
        ("ALIGN", (7, 0), (7, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("FONTNAME", (6, 1), (6, -1), "Helvetica-Bold"),
        ("TEXTCOLOR", (6, 1), (6, -1), colors.HexColor("#065F46")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#94A3B8")),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.extend([tbl, Spacer(1, 5 * mm)])

    # Methodology & Entity Footer
    footer_text = (
        "<b>Methodology:</b> Active portal listings deduplicated by project, configuration, and carpet area. "
        "All asking rates normalized to RERA carpet-area PPSF against live micro-market configuration medians.<br/>"
        "<b>Issued by REALEST</b> (Mumbai) | Udyam Reg. No.: UDYAM-MH-18-0601371 | For Brokerage &amp; Advisory Evaluation Only."
    )
    story.append(Paragraph(footer_text, ParagraphStyle("Foot", fontName="Helvetica", fontSize=7.5, leading=10.5, textColor=colors.HexColor("#475569"))))
    doc.build(story)
    print(f"Saved 1-page PDF -> {out_pdf}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True, help="Path to mda_shortlist.py CSV export")
    ap.add_argument("--out", default="ghatkopar_outlier_sheet.pdf", help="Output 1-page PDF path")
    ap.add_argument("--max-rows", type=int, default=12)
    args = ap.parse_args()
    build_pdf(args.csv, args.out, args.max_rows)