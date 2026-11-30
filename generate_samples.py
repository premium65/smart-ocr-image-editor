"""Generate realistic sample PNG designs and static fallback OCR metadata."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ocr_engine import analyze_image

BASE_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = BASE_DIR / "static" / "samples"
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

FONT_INTER_REGULAR = "/usr/share/fonts/truetype/macos/Inter-Regular.ttf"
FONT_INTER_MEDIUM = "/usr/share/fonts/truetype/macos/Inter-Medium.ttf"
FONT_INTER_BOLD = "/usr/share/fonts/truetype/macos/Inter-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/macos/JetBrainsMono-Regular.ttf"
FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def draw_vertical_gradient(
    width: int,
    height: int,
    top_rgb: tuple[int, int, int],
    bottom_rgb: tuple[int, int, int],
) -> Image.Image:
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(height - 1, 1)
        r = int(top_rgb[0] * (1 - t) + bottom_rgb[0] * t)
        g = int(top_rgb[1] * (1 - t) + bottom_rgb[1] * t)
        b = int(top_rgb[2] * (1 - t) + bottom_rgb[2] * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    return img


def generate_payment_sample(out_path: Path) -> None:
    """Create a realistic sample payment confirmation test design."""
    w, h = 840, 1020
    img = Image.new("RGB", (w, h), (244, 246, 250))
    draw = ImageDraw.Draw(img)

    # Outer card
    card = (56, 48, w - 56, h - 48)
    draw.rounded_rectangle(card, radius=24, fill=(255, 255, 255), outline=(226, 232, 240), width=2)

    # Top accent banner
    draw.rounded_rectangle((56, 48, w - 56, 246), radius=24, fill=(15, 23, 42))
    draw.rectangle((56, 210, w - 56, 246), fill=(15, 23, 42))

    # Checkmark circle
    cx = w // 2
    draw.ellipse((cx - 32, 78, cx + 32, 142), fill=(16, 185, 129))
    draw.line([(cx - 13, 110), (cx - 3, 121), (cx + 16, 99)], fill=(255, 255, 255), width=5)

    f_title = load_font(FONT_INTER_BOLD, 30)
    f_sub = load_font(FONT_INTER_REGULAR, 19)
    f_amount = load_font(FONT_INTER_BOLD, 56)
    f_label = load_font(FONT_INTER_MEDIUM, 20)
    f_value = load_font(FONT_INTER_BOLD, 20)
    f_mono = load_font(FONT_MONO, 19)
    f_small = load_font(FONT_INTER_REGULAR, 17)

    draw.text((cx, 172), "Payment Confirmation", fill=(255, 255, 255), font=f_title, anchor="mm")
    draw.text((cx, 210), "Transfer Completed Successfully", fill=(148, 163, 184), font=f_sub, anchor="mm")

    # Amount section
    draw.text((cx, 302), "TOTAL AMOUNT PAID", fill=(100, 116, 139), font=f_small, anchor="mm")
    draw.text((cx, 356), "$248.50", fill=(15, 23, 42), font=f_amount, anchor="mm")

    # Divider
    draw.line([(104, 418), (w - 104, 418)], fill=(226, 232, 240), width=2)

    # Detail rows
    rows = [
        ("Merchant", "Northwind Studio LLC", f_value, (15, 23, 42)),
        ("Date", "Nov 30, 2026", f_value, (15, 23, 42)),
        ("Time", "04:15 PM", f_value, (15, 23, 42)),
        ("Transaction ID", "TXN-8841209", f_mono, (30, 64, 175)),
        ("Payment Method", "Visa Ending 4821", f_value, (15, 23, 42)),
        ("Service Fee", "$2.50", f_value, (15, 23, 42)),
        ("Status", "Completed", f_value, (5, 150, 105)),
    ]

    y = 460
    for label, value, val_font, val_color in rows:
        draw.text((112, y), label, fill=(100, 116, 139), font=f_label, anchor="lm")
        draw.text((w - 112, y), value, fill=val_color, font=val_font, anchor="rm")
        y += 62
        if label != "Status":
            draw.line([(112, y - 30), (w - 112, y - 30)], fill=(241, 245, 249), width=1)

    # Footer box
    draw.rounded_rectangle((104, 886, w - 104, 944), radius=12, fill=(248, 250, 252), outline=(226, 232, 240), width=1)
    draw.text((cx, 915), "Support Reference: INV-2026-4410", fill=(71, 85, 105), font=f_small, anchor="mm")

    img.save(out_path, "PNG")


def generate_event_poster_sample(out_path: Path) -> None:
    """Create a dark-gradient event poster/ticket design to showcase gradient inpainting & light-on-dark OCR."""
    w, h = 960, 640
    img = draw_vertical_gradient(w, h, (15, 23, 42), (30, 58, 138))
    draw = ImageDraw.Draw(img)

    # Subtle decorative geometric rings on right side
    draw.ellipse((680, -80, 1040, 280), outline=(59, 130, 246), width=3)
    draw.ellipse((740, 380, 1060, 700), outline=(251, 191, 36), width=2)

    # Left vertical accent bar
    draw.rectangle((64, 72, 72, 568), fill=(251, 191, 36))

    f_kicker = load_font(FONT_INTER_BOLD, 20)
    f_hero = load_font(FONT_SERIF_BOLD, 56)
    f_sub = load_font(FONT_INTER_REGULAR, 24)
    f_label = load_font(FONT_INTER_MEDIUM, 18)
    f_val = load_font(FONT_INTER_BOLD, 24)
    f_badge = load_font(FONT_MONO, 20)

    draw.text((104, 88), "ANNUAL DESIGN SUMMIT", fill=(251, 191, 36), font=f_kicker)
    draw.text((104, 136), "Future of Visual", fill=(255, 255, 255), font=f_hero)
    draw.text((104, 206), "Interfaces 2026", fill=(255, 255, 255), font=f_hero)
    draw.text(
        (104, 294),
        "Keynotes, live workshops, and typography labs",
        fill=(203, 213, 225),
        font=f_sub,
    )

    # Info cards row
    card_y1, card_y2 = 382, 512
    draw.rounded_rectangle((104, card_y1, 344, card_y2), radius=14, fill=(23, 37, 84), outline=(59, 130, 246), width=2)
    draw.text((128, 408), "EVENT DATE", fill=(147, 197, 253), font=f_label)
    draw.text((128, 448), "Dec 14, 2026", fill=(255, 255, 255), font=f_val)

    draw.rounded_rectangle((368, card_y1, 608, card_y2), radius=14, fill=(23, 37, 84), outline=(59, 130, 246), width=2)
    draw.text((392, 408), "START TIME", fill=(147, 197, 253), font=f_label)
    draw.text((392, 448), "09:30 AM", fill=(255, 255, 255), font=f_val)

    draw.rounded_rectangle((632, card_y1, 888, card_y2), radius=14, fill=(23, 37, 84), outline=(251, 191, 36), width=2)
    draw.text((656, 408), "PASS PRICE", fill=(253, 224, 71), font=f_label)
    draw.text((656, 448), "$149.00", fill=(255, 255, 255), font=f_val)

    draw.text((104, 548), "Dubai Design District Hall B", fill=(226, 232, 240), font=f_sub)
    draw.text((680, 550), "SEAT: VIP-204", fill=(251, 191, 36), font=f_badge)

    img.save(out_path, "PNG")


def generate_product_card_sample(out_path: Path) -> None:
    """Create a clean light-mode product specification & promo card."""
    w, h = 920, 620
    img = Image.new("RGB", (w, h), (250, 250, 249))
    draw = ImageDraw.Draw(img)

    # Main white container
    draw.rounded_rectangle((36, 36, w - 36, h - 36), radius=22, fill=(255, 255, 255), outline=(231, 229, 228), width=2)

    # Left visual panel (minimalist camera/audio hardware illustration)
    draw.rounded_rectangle((68, 68, 380, h - 68), radius=16, fill=(245, 245, 244))
    draw.rounded_rectangle((116, 152, 332, 446), radius=28, fill=(28, 25, 23))
    draw.ellipse((158, 214, 290, 346), fill=(41, 37, 36), outline=(120, 113, 108), width=4)
    draw.ellipse((188, 244, 260, 316), fill=(15, 23, 42), outline=(56, 189, 248), width=3)
    draw.ellipse((212, 268, 236, 292), fill=(56, 189, 248))
    draw.rounded_rectangle((174, 380, 274, 404), radius=10, fill=(68, 64, 60))

    f_tag = load_font(FONT_INTER_BOLD, 16)
    f_title = load_font(FONT_INTER_BOLD, 38)
    f_desc = load_font(FONT_INTER_REGULAR, 20)
    f_price = load_font(FONT_INTER_BOLD, 44)
    f_label = load_font(FONT_INTER_MEDIUM, 18)
    f_val = load_font(FONT_INTER_BOLD, 19)
    f_mono = load_font(FONT_MONO, 18)

    # Badge
    draw.rounded_rectangle((420, 84, 594, 118), radius=17, fill=(239, 246, 255))
    draw.text((442, 92), "LIMITED EDITION", fill=(29, 78, 216), font=f_tag)

    draw.text((420, 144), "AeroLens Pro M4", fill=(28, 25, 23), font=f_title)
    draw.text((420, 204), "Precision compact optics for studio creators", fill=(87, 83, 78), font=f_desc)

    draw.text((420, 262), "$699.00", fill=(15, 23, 42), font=f_price)
    draw.line([(420, 336), (840, 336)], fill=(231, 229, 228), width=2)

    specs = [
        ("Release Date", "Oct 18, 2026", f_val),
        ("Model SKU", "AL-4092", f_mono),
        ("Battery Life", "18 Hours", f_val),
        ("Warranty", "24 Months", f_val),
    ]
    y = 372
    for label, val, vf in specs:
        draw.text((420, y), label, fill=(120, 113, 108), font=f_label)
        draw.text((660, y), val, fill=(28, 25, 23), font=vf)
        y += 46

    img.save(out_path, "PNG")


def main() -> None:
    samples = [
        ("payment-sample", "Payment Confirmation (Sample)", SAMPLES_DIR / "payment-sample.png", generate_payment_sample),
        ("event-poster", "Event Summit Poster", SAMPLES_DIR / "event-poster.png", generate_event_poster_sample),
        ("product-card", "Product Spec Card", SAMPLES_DIR / "product-card.png", generate_product_card_sample),
    ]

    fallback_bundle = {}
    for key, label, path, fn in samples:
        fn(path)
        raw = path.read_bytes()
        analysis = analyze_image(raw, uploaded=(key == "payment-sample"))
        fallback_bundle[key] = {
            "id": key,
            "label": label,
            "src": f"static/samples/{path.name}",
            "filename": path.name,
            "analysis": analysis,
        }
        print(
            f"[{key}] {analysis['width']}x{analysis['height']} -> "
            f"{len(analysis['fields'])} fields, financial={analysis['financialDetection']['isFinancial']}"
        )
        for f in analysis["fields"]:
            print(
                f"   - ({f['type']:6}) {f['text']!r:36} "
                f"box=({f['box']['x']},{f['box']['y']},{f['box']['width']}x{f['box']['height']}) "
                f"size={f['style']['fontSize']}px wt={f['style']['fontWeight']} "
                f"color={f['style']['color']} bg={f['style']['backgroundColor']} align={f['style']['align']}"
            )

    fallback_js = (
        "// Pre-analyzed sample data used as offline fallback when static hosting is used without Flask.\n"
        f"window.SAMPLE_FALLBACK_DATA = {json.dumps(fallback_bundle)};\n"
    )
    (BASE_DIR / "static" / "fallback-data.js").write_text(fallback_js, encoding="utf-8")
    print("Wrote static/fallback-data.js")


if __name__ == "__main__":
    main()
