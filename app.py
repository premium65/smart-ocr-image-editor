"""Flask local server for Smart OCR Image Editor."""

from __future__ import annotations

import os
from pathlib import Path

import cv2
import pytesseract
from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import RequestEntityTooLarge

from ocr_engine import analyze_image, decode_uploaded_image, inpaint_region

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024  # 15 MB upload cap


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(_err: RequestEntityTooLarge):
    return (
        jsonify({"error": "Image file is too large. Maximum supported file size is 15 MB."}),
        413,
    )


@app.get("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/api/health")
def health():
    try:
        tess_version = str(pytesseract.get_tesseract_version())
        tess_ok = True
    except Exception as exc:
        tess_version = f"unavailable ({exc})"
        tess_ok = False

    return jsonify(
        {
            "status": "ok" if tess_ok else "degraded",
            "mode": "local-python",
            "tesseract": tess_version,
            "opencv": cv2.__version__,
        }
    )


@app.post("/api/analyze")
def api_analyze():
    if "image" not in request.files:
        return jsonify({"error": "No image file provided in 'image' form field."}), 400

    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "Please select a PNG, JPG, JPEG, or WebP image."}), 400

    raw_bytes = file.read()
    try:
        result = analyze_image(raw_bytes)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except RuntimeError as exc:
        return jsonify({"error": f"OCR processing failed: {exc}"}), 500
    except Exception:
        return jsonify({"error": "Unexpected error while analyzing the image."}), 500

    return jsonify(result)


@app.post("/api/inpaint-region")
def api_inpaint_region():
    if "image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    try:
        x = int(round(float(request.form.get("x", 0))))
        y = int(round(float(request.form.get("y", 0))))
        w = int(round(float(request.form.get("width", 0))))
        h = int(round(float(request.form.get("height", 0))))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid region coordinates."}), 400

    if w <= 0 or h <= 0:
        return jsonify({"error": "Region width and height must be positive."}), 400

    raw_bytes = request.files["image"].read()
    try:
        rgb_img, _ = decode_uploaded_image(raw_bytes)
        patch = inpaint_region(rgb_img, x, y, w, h)
        patch.pop("_mask", None)
        patch.pop("_patchBounds", None)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Failed to reconstruct background patch."}), 500

    return jsonify(patch)


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5741"))
    app.run(host=host, port=port, debug=False, threaded=True)
