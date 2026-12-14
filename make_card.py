import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

OUT_PATH = "realest_business_card.png"

# Find your logo file automatically in the current folder
logo_candidates = [
    "Realest OG logo.jpg",
    "Realest OG logo.png",
    "realest_logo.jpg",
    "realest_logo.png",
    "logo.jpg",
    "logo.png",
]
LOGO_PATH = next((f for f in logo_candidates if os.path.exists(f)), None)

W, H = 1050, 600
BG = (11, 11, 11)
WHITE = (255, 255, 255)
SILVER = (190, 190, 190)
MUTED = (130, 130, 130)
RULE = (46, 46, 46)

card = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(card)

# Institutional double border
draw.rectangle([26, 26, W - 26, H - 26], outline=WHITE, width=2)
draw.rectangle([34, 34, W - 34, H - 34], outline=RULE, width=1)

# Vertical divider separating logo panel and details panel
DIV_X = 415
draw.line([(DIV_X, 56), (DIV_X, H - 56)], fill=RULE, width=1)

def load_font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

font_name = load_font([r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"], 38)
font_title = load_font([r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"], 20)
font_body = load_font([r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"], 18)
font_body_b = load_font([r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"], 18)
font_mono = load_font([r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\lucon.ttf"], 15)
font_mono_b = load_font([r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\consola.ttf"], 15)

# Left Panel: Extract & invert REALEST logo cleanly onto dark background
if LOGO_PATH:
    raw = Image.open(LOGO_PATH).convert("L")
    inv = ImageOps.invert(raw)
    alpha = inv.point(lambda p: 0 if p < 70 else min(255, int((p - 70) * 255 / 130)))
    white_logo = Image.new("RGBA", raw.size, (255, 255, 255, 0))
    white_logo.putalpha(alpha)

    max_w, max_h = 330, 250
    scale = min(max_w / raw.width, max_h / raw.height)
    new_size = (int(raw.width * scale), int(raw.height * scale))
    white_logo = white_logo.resize(new_size, Image.Resampling.LANCZOS)

    lx = 34 + ((DIV_X - 34) - new_size[0]) // 2
    ly = 165
    card.paste(white_logo, (lx, ly), white_logo)
else:
    print("Note: Logo file not found in folder; generating text-only left panel.")

# Left Panel Tagline
tagline = "NO HYPE. JUST LOGIC."
tbbox = draw.textbbox((0, 0), tagline, font=font_mono_b)
tw = tbbox[2] - tbbox[0]
draw.text((34 + ((DIV_X - 34) - tw) // 2, 475), tagline, fill=SILVER, font=font_mono_b)

# Right Panel: Identity, Services, Contact & Udyam
RX = DIV_X + 35
RIGHT_EDGE = W - 58

draw.text((RX, 56), "REAL ESTATE ANALYTICS & PROPTECH", fill=MUTED, font=font_mono_b)
draw.text((RX, 84), "BHAVESH SHENGAL", fill=WHITE, font=font_name)
draw.text((RX, 134), "Founder  —  REALEST", fill=SILVER, font=font_title)

draw.line([(RX, 170), (RIGHT_EDGE, 170)], fill=RULE, width=1)

draw.text((RX, 188), "SERVICES", fill=MUTED, font=font_mono_b)
services = [
    "▪  Micro-Deal Alert  (RERA-Carpet Resale Screening)",
    "▪  SanctionSnitch  (Home Loan Pre-Qualification)",
    "▪  Financial Models  (Feasibility & Deal Underwriting)",
]
y = 216
for item in services:
    draw.text((RX, y), item, fill=WHITE, font=font_body)
    y += 32

draw.line([(RX, 324), (RIGHT_EDGE, 324)], fill=RULE, width=1)

draw.text((RX, 342), "CONTACT & OFFICE", fill=MUTED, font=font_mono_b)
draw.text((RX, 370), "Phone / WhatsApp :  +91 9653105418", fill=WHITE, font=font_body_b)
draw.text((RX, 398), "Email :  realest281@gmail.com", fill=WHITE, font=font_body)
draw.text((RX, 432), "704, Suryadarshan Society, Gavanpada,", fill=SILVER, font=font_body)
draw.text((RX, 458), "Mulund East, Mumbai 400081", fill=SILVER, font=font_body)

draw.line([(RX, 502), (RIGHT_EDGE, 502)], fill=RULE, width=1)
draw.text((RX, 520), "UDYAM REG. NO.:  UDYAM-MH-18-0601371", fill=SILVER, font=font_mono_b)

card.save(OUT_PATH, quality=95)
print(f"Saved {OUT_PATH}")