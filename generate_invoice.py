import argparse
from datetime import datetime, timedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def build_invoice(args):
    c = canvas.Canvas(args.out, pagesize=A4)
    width, height = A4
    margin = 44
    right_x = width - margin

    # Top Accent Bar
    c.setFillColor(colors.HexColor("#111111"))
    c.rect(0, height - 14, width, 14, fill=1, stroke=0)

    # Header Left: REALEST Brand & Udyam
    y = height - 54
    c.setFillColor(colors.HexColor("#111111"))
    c.setFont("Helvetica-Bold", 22)
    c.drawString(margin, y, "REALEST")

    c.setFillColor(colors.HexColor("#555555"))
    c.setFont("Helvetica", 8.5)
    c.drawString(margin, y - 15, "REAL ESTATE ANALYTICS & DEAL INTELLIGENCE")

    c.setFillColor(colors.HexColor("#111111"))
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(margin, y - 30, "UDYAM REG. NO.: UDYAM-MH-18-0601371")

    # Header Right: Invoice Meta
    c.setFont("Helvetica-Bold", 20)
    c.drawRightString(right_x, y, "INVOICE")

    issue_dt = datetime.strptime(args.date, "%d-%m-%Y") if args.date else datetime.now()
    end_dt = issue_dt + timedelta(days=30)

    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#333333"))
    c.drawRightString(right_x, y - 18, f"Invoice No: {args.inv_no}")
    c.drawRightString(right_x, y - 32, f"Issue Date: {issue_dt.strftime('%d %b %Y')}")

    # Status Badge
    status_upper = args.status.upper()
    badge_bg = colors.HexColor("#111111") if status_upper == "PAID" else colors.HexColor("#E5E5E5")
    badge_fg = colors.white if status_upper == "PAID" else colors.HexColor("#111111")
    badge_w = 104
    c.setFillColor(badge_bg)
    c.roundRect(right_x - badge_w, y - 54, badge_w, 17, 3, fill=1, stroke=0)
    c.setFillColor(badge_fg)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawCentredString(right_x - badge_w / 2, y - 48.5, status_upper)

    # Divider
    y -= 72
    c.setStrokeColor(colors.HexColor("#CCCCCC"))
    c.setLineWidth(0.8)
    c.line(margin, y, right_x, y)

    # Two-Column Party Details
    y -= 22
    col2_x = width / 2 + 12

    c.setFillColor(colors.HexColor("#666666"))
    c.setFont("Helvetica-Bold", 8)
    c.drawString(margin, y, "ISSUED BY (SUPPLIER)")
    c.drawString(col2_x, y, "BILLED TO (CLIENT)")

    y -= 15
    c.setFillColor(colors.HexColor("#111111"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(margin, y, "REALEST (Prop. Bhavesh Shengal)")
    c.drawString(col2_x, y, args.client)

    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#333333"))
    c.drawString(margin, y - 14, "704, Suryadarshan Society, Gavanpada,")
    c.drawString(margin, y - 27, "Mulund East, Mumbai 400081, Maharashtra")
    c.drawString(margin, y - 40, "Phone / WhatsApp: +91 9653105418")
    c.drawString(margin, y - 53, "Email: realest281@gmail.com")

    client_y = y - 14
    if args.firm:
        c.drawString(col2_x, client_y, args.firm)
        client_y -= 13
    c.drawString(col2_x, client_y, f"Micro-Market: {args.area}, Mumbai")
    client_y -= 13
    if args.client_phone:
        c.drawString(col2_x, client_y, f"Phone: {args.client_phone}")
        client_y -= 13
    if args.client_gst:
        c.drawString(col2_x, client_y, f"Client GSTIN: {args.client_gst}")

    # Line Item Table Header
    y -= 86
    c.setFillColor(colors.HexColor("#111111"))
    c.rect(margin, y - 6, right_x - margin, 22, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(margin + 8, y + 1, "#")
    c.drawString(margin + 32, y + 1, "SERVICE DESCRIPTION")
    c.drawString(margin + 315, y + 1, "SUBSCRIPTION WINDOW")
    c.drawRightString(right_x - 8, y + 1, "AMOUNT (INR)")

    # Line Item Row
    y -= 28
    c.setFillColor(colors.HexColor("#111111"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(margin + 8, y, "01")
    c.drawString(margin + 32, y, f"Micro-Deal Alert (MDA) — {args.tier} Plan")

    period_str = f"{issue_dt.strftime('%d %b %Y')} - {end_dt.strftime('%d %b %Y')}"
    c.setFont("Helvetica", 9)
    c.drawString(margin + 315, y, period_str)

    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(right_x - 8, y, f"Rs. {args.amount:,.2f}")

    # Sub-description lines
    c.setFillColor(colors.HexColor("#444444"))
    c.setFont("Helvetica", 8.5)
    c.drawString(margin + 32, y - 14, f"Target Pocket: {args.area} (Bi-Weekly WhatsApp Delivery: Mon & Thu)")
    c.drawString(margin + 32, y - 26, "Includes automated portal deduplication, live RERA-carpet PPSF")
    c.drawString(margin + 32, y - 38, "benchmarking, and direct owner / 50-50 co-brokerage contact links.")

    y -= 52
    c.setStrokeColor(colors.HexColor("#DDDDDD"))
    c.line(margin, y, right_x, y)

    # Totals Section
    y -= 22
    label_x = right_x - 195
    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#333333"))
    c.drawString(label_x, y, "Subtotal:")
    c.drawRightString(right_x - 8, y, f"Rs. {args.amount:,.2f}")

    y -= 16
    c.drawString(label_x, y, "GST (Unregistered MSME):")
    c.drawRightString(right_x - 8, y, "Rs. 0.00")

    y -= 22
    c.setFillColor(colors.HexColor("#F3F3F3"))
    c.rect(label_x - 8, y - 6, right_x - (label_x - 8), 22, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#111111"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(label_x, y + 1, "TOTAL PAYABLE:")
    c.drawRightString(right_x - 8, y + 1, f"Rs. {args.amount:,.2f}")

    # Payment & Statutory Notes Box
    y -= 44
    box_h = 112
    c.setStrokeColor(colors.HexColor("#CCCCCC"))
    c.setFillColor(colors.HexColor("#FAFAFA"))
    c.rect(margin, y - box_h + 14, right_x - margin, box_h, fill=1, stroke=1)

    c.setFillColor(colors.HexColor("#111111"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(margin + 12, y - 2, "PAYMENT INSTRUCTIONS & TERMS")

    c.setFont("Helvetica", 8.5)
    c.setFillColor(colors.HexColor("#333333"))
    notes = [
        f"• UPI / Mobile Transfer: {args.upi}  (Account Holder: Bhavesh Shengal)",
        "• Activation: Subscription slot locks upon payment confirmation; share payment screenshot on WhatsApp.",
        "• Exclusivity: Access is strictly capped at 3 active desks per micro-market during the active cycle.",
        "• Tax Declaration: Commercial invoice issued by an MSME not registered under GST (aggregate turnover below",
        "  the Rs. 20 lakh services threshold); no GST is charged and Input Tax Credit is not applicable.",
    ]
    ny = y - 18
    for line in notes:
        c.drawString(margin + 12, ny, line)
        ny -= 13

    # Footer
    c.setStrokeColor(colors.HexColor("#DDDDDD"))
    c.line(margin, 58, right_x, 58)
    c.setFillColor(colors.HexColor("#666666"))
    c.setFont("Helvetica", 8)
    c.drawString(margin, 44, "REALEST  |  UDYAM-MH-18-0601371  |  Mulund East, Mumbai 400081")
    c.drawRightString(right_x, 44, "Computer-generated invoice • No signature required")

    c.save()
    print(f"Generated invoice: {args.out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate REALEST Non-GST Commercial Invoice PDF")
    parser.add_argument("--inv-no", default="REALEST-2026-001", help="Invoice number")
    parser.add_argument("--client", required=True, help="Broker / contact person name")
    parser.add_argument("--firm", default="", help="Brokerage / agency name")
    parser.add_argument("--area", default="Matunga East", help="Subscribed micro-market")
    parser.add_argument("--tier", default="Solo Desk", help="Plan tier (Solo Desk / Small Team / Agency)")
    parser.add_argument("--amount", type=float, default=3000.0, help="Amount in INR")
    parser.add_argument("--client-phone", default="", help="Client WhatsApp/phone")
    parser.add_argument("--client-gst", default="", help="Optional client GSTIN")
    parser.add_argument("--upi", default="+91 9653105418", help="UPI ID or mobile number")
    parser.add_argument("--status", default="DUE ON RECEIPT", help="DUE ON RECEIPT or PAID")
    parser.add_argument("--date", default="", help="Optional issue date DD-MM-YYYY")
    parser.add_argument("--out", default="REALEST_Invoice_001.pdf", help="Output PDF path")
    args = parser.parse_args()
    build_invoice(args)