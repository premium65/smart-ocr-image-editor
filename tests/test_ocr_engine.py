"""Automated tests for local OCR detection, appearance matching, OpenCV inpainting, and Flask API."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import app as flask_app
from ocr_engine import analyze_image, classify_field_type, detect_financial_document

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "static" / "samples"


def test_field_type_classification():
    assert classify_field_type("$248.50") == "amount"
    assert classify_field_type("AED 1,250.00") == "amount"
    assert classify_field_type("Nov 30, 2026") == "date"
    assert classify_field_type("2026-11-30") == "date"
    assert classify_field_type("04:15 PM") == "time"
    assert classify_field_type("TXN-8841209") == "number"
    assert classify_field_type("Northwind Studio LLC") == "text"


def test_analyze_payment_sample_detects_fields_and_financial_safeguard():
    raw = (SAMPLES_DIR / "payment-sample.png").read_bytes()
    result = analyze_image(raw)

    assert result["width"] == 840
    assert result["height"] == 1020
    assert result["format"] == "PNG"
    assert result["cleanBaseDataUrl"].startswith("data:image/png;base64,")

    texts = [f["text"] for f in result["fields"]]
    assert any("248.50" in t for t in texts)
    assert any("Nov 30, 2026" in t for t in texts)
    assert any("04:15 PM" in t for t in texts)
    assert any("TXN-8841209" in t for t in texts)

    amount_field = next(f for f in result["fields"] if "248.50" in f["text"])
    assert amount_field["type"] == "amount"
    assert amount_field["text"] == "248.50"
    assert amount_field["currencyIcon"] is not None
    assert amount_field["currencyIcon"]["symbol"] == "$"
    assert amount_field["currencyIcon"]["dataUrl"].startswith("data:image/png;base64,")
    assert amount_field["style"]["color"].lower() == "#0f172a"
    assert 48 <= amount_field["style"]["fontSize"] <= 66
    assert amount_field["patchDataUrl"].startswith("data:image/png;base64,")

    fin = result["financialDetection"]
    assert fin["isFinancial"] is True
    assert fin["requiredLabel"] == "SAMPLE — NOT A REAL PAYMENT"


def test_analyze_dark_gradient_poster_detects_light_text():
    raw = (SAMPLES_DIR / "event-poster.png").read_bytes()
    result = analyze_image(raw)

    assert result["width"] == 960
    assert result["height"] == 640
    assert result["financialDetection"]["isFinancial"] is False

    texts = [f["text"] for f in result["fields"]]
    assert any("Future of Visual" in t for t in texts)
    assert any("Dec 14, 2026" in t for t in texts)
    assert any("09:30 AM" in t for t in texts)
    assert any("149.00" in t for t in texts)

    hero = next(f for f in result["fields"] if "Future of Visual" in f["text"])
    # Hero text is white (#ffffff)
    assert hero["style"]["color"].lower() == "#ffffff"


def test_analyze_product_card_and_webp_jpeg_formats():
    png_path = SAMPLES_DIR / "product-card.png"
    with Image.open(png_path) as img:
        for fmt in ("JPEG", "WEBP"):
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format=fmt)
            result = analyze_image(buf.getvalue())
            assert result["format"] == fmt
            assert result["width"] == 920
            assert result["height"] == 620
            assert result["financialDetection"]["isFinancial"] is False
            texts = [f["text"] for f in result["fields"]]
            assert any("699.00" in t for t in texts)
            assert any("AL-4092" in t for t in texts)


def test_rupee_currency_icon_and_exact_color_preservation():
    img = Image.new("RGB", (760, 1000), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
    font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 76)

    draw.text((240, 120), "q251146045@ybl", fill=(31, 41, 55), font=font_sm)
    draw.text((230, 260), "₹8,500", fill=(28, 35, 45), font=font_lg)
    draw.text((130, 390), "Eight Thousand Five Hundred Rupees", fill=(71, 85, 105), font=font_sm)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    result = analyze_image(buf.getvalue(), uploaded=True)

    amount_field = next(f for f in result["fields"] if f["text"] == "8,500")
    assert amount_field["type"] == "amount"
    assert amount_field["currencyIcon"] is not None
    assert amount_field["currencyIcon"]["symbol"] == "₹"
    assert amount_field["currencyIcon"]["dataUrl"].startswith("data:image/png;base64,")
    assert amount_field["style"]["color"].lower() == "#1c232d"
    assert amount_field["style"]["align"] == "center"
    assert 66 <= amount_field["style"]["fontSize"] <= 84
    assert amount_field["capMetrics"] is not None
    # Cap height excludes the comma descender so edited digits match the original digit height exactly
    assert amount_field["capMetrics"]["capHeight"] < amount_field["box"]["height"]
    assert result["financialDetection"]["requiresSampleWatermark"] is True


def test_financial_detector_rules():
    non_financial = [
        {"text": "Summer Music Festival", "type": "text"},
        {"text": "June 12, 2026", "type": "date"},
    ]
    built_in_res = detect_financial_document(non_financial, uploaded=False)
    assert built_in_res["isFinancial"] is False
    assert built_in_res["requiresSampleWatermark"] is False

    # Uploaded images fail closed and always require the sample watermark
    uploaded_res = detect_financial_document(non_financial, uploaded=True)
    assert uploaded_res["isFinancial"] is False
    assert uploaded_res["requiresSampleWatermark"] is True

    financial = [
        {"text": "Payment Confirmation", "type": "text"},
        {"text": "$42.00", "type": "amount"},
    ]
    fin_res = detect_financial_document(financial, uploaded=False)
    assert fin_res["isFinancial"] is True
    assert fin_res["requiresSampleWatermark"] is True


def test_flask_api_endpoints(monkeypatch):
    flask_app.ANALYZE_LIMITER.reset()
    flask_app.INPAINT_LIMITER.reset()
    client = flask_app.app.test_client()

    r_index = client.get("/")
    assert r_index.status_code == 200
    assert b"Smart OCR Image Editor" in r_index.data

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    health = r_health.get_json()
    assert health["status"] == "ok"
    assert health["mode"] == "local-python"

    # Health endpoint must not leak internal exception strings when Tesseract fails
    def _boom():
        raise RuntimeError("/internal/secret/path failure")

    monkeypatch.setattr(flask_app.pytesseract, "get_tesseract_version", _boom)
    r_degraded = client.get("/api/health")
    assert r_degraded.status_code == 200
    degraded = r_degraded.get_json()
    assert degraded["status"] == "degraded"
    assert degraded["tesseract"] == "unavailable"
    assert "/internal/secret/path" not in str(degraded)
    monkeypatch.undo()

    # Reject non-image upload cleanly
    r_bad = client.post(
        "/api/analyze",
        data={"image": (io.BytesIO(b"not an image"), "bad.txt")},
        content_type="multipart/form-data",
    )
    assert r_bad.status_code == 400
    assert "error" in r_bad.get_json()

    # Valid analysis upload fails closed on sample watermarking
    raw = (SAMPLES_DIR / "product-card.png").read_bytes()
    r_ok = client.post(
        "/api/analyze",
        data={"image": (io.BytesIO(raw), "product-card.png")},
        content_type="multipart/form-data",
    )
    assert r_ok.status_code == 200
    payload = r_ok.get_json()
    assert len(payload["fields"]) >= 8
    assert payload["financialDetection"]["requiresSampleWatermark"] is True

    # Inpaint region endpoint
    r_patch = client.post(
        "/api/inpaint-region",
        data={
            "image": (io.BytesIO(raw), "product-card.png"),
            "x": "420",
            "y": "145",
            "width": "320",
            "height": "40",
        },
        content_type="multipart/form-data",
    )
    assert r_patch.status_code == 200
    patch_json = r_patch.get_json()
    assert patch_json["patchDataUrl"].startswith("data:image/png;base64,")


def test_rate_limiting_enforced():
    tight_limiter = flask_app.SlidingWindowRateLimiter(max_requests=2, window_seconds=60.0)
    orig = flask_app.ANALYZE_LIMITER
    flask_app.ANALYZE_LIMITER = tight_limiter
    try:
        client = flask_app.app.test_client()
        for _ in range(2):
            r = client.post("/api/analyze")
            assert r.status_code == 400
        r_limited = client.post("/api/analyze")
        assert r_limited.status_code == 429
        assert "Retry-After" in r_limited.headers
    finally:
        flask_app.ANALYZE_LIMITER = orig
