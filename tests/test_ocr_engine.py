"""Automated tests for local OCR detection, appearance matching, OpenCV inpainting, and Flask API."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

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
    assert any("$248.50" in t for t in texts)
    assert any("Nov 30, 2026" in t for t in texts)
    assert any("04:15 PM" in t for t in texts)
    assert any("TXN-8841209" in t for t in texts)

    amount_field = next(f for f in result["fields"] if "$248.50" in f["text"])
    assert amount_field["type"] == "amount"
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
    assert any("$149.00" in t for t in texts)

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
            assert any("$699.00" in t for t in texts)
            assert any("AL-4092" in t for t in texts)


def test_financial_detector_rules():
    non_financial = [
        {"text": "Summer Music Festival", "type": "text"},
        {"text": "June 12, 2026", "type": "date"},
    ]
    assert detect_financial_document(non_financial)["isFinancial"] is False

    financial = [
        {"text": "Payment Confirmation", "type": "text"},
        {"text": "$42.00", "type": "amount"},
    ]
    assert detect_financial_document(financial)["isFinancial"] is True


def test_flask_api_endpoints():
    client = flask_app.app.test_client()

    r_index = client.get("/")
    assert r_index.status_code == 200
    assert b"Smart OCR Image Editor" in r_index.data

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    health = r_health.get_json()
    assert health["status"] == "ok"
    assert health["mode"] == "local-python"

    # Reject non-image upload cleanly
    r_bad = client.post(
        "/api/analyze",
        data={"image": (io.BytesIO(b"not an image"), "bad.txt")},
        content_type="multipart/form-data",
    )
    assert r_bad.status_code == 400
    assert "error" in r_bad.get_json()

    # Valid analysis upload
    raw = (SAMPLES_DIR / "product-card.png").read_bytes()
    r_ok = client.post(
        "/api/analyze",
        data={"image": (io.BytesIO(raw), "product-card.png")},
        content_type="multipart/form-data",
    )
    assert r_ok.status_code == 200
    payload = r_ok.get_json()
    assert len(payload["fields"]) >= 8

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
