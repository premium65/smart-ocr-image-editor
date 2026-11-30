"""Flask local server for Smart OCR Image Editor."""

from __future__ import annotations

import os
import threading
import time
from collections import deque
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


class SlidingWindowRateLimiter:
    """Thread-safe, memory-bounded per-client sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: float, max_tracked_keys: int = 1024) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_tracked_keys = max_tracked_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            if len(self._hits) >= self.max_tracked_keys and key not in self._hits:
                self._prune_locked(cutoff)
                if len(self._hits) >= self.max_tracked_keys:
                    oldest_key = next(iter(self._hits))
                    del self._hits[oldest_key]

            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                return False, retry_after

            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def _prune_locked(self, cutoff: float) -> None:
        stale = [k for k, dq in self._hits.items() if not dq or dq[-1] <= cutoff]
        for k in stale:
            del self._hits[k]


ANALYZE_LIMITER = SlidingWindowRateLimiter(max_requests=10, window_seconds=60.0)
INPAINT_LIMITER = SlidingWindowRateLimiter(max_requests=30, window_seconds=60.0)
COMPUTE_SEMAPHORE = threading.Semaphore(2)


def _client_key() -> str:
    return request.remote_addr or "local"


def _rate_limit_response(retry_after: int):
    resp = jsonify(
        {
            "error": f"Too many requests. Please wait {retry_after} seconds before trying again."
        }
    )
    resp.status_code = 429
    resp.headers["Retry-After"] = str(retry_after)
    return resp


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
    except Exception:
        tess_version = "unavailable"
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
    allowed, retry_after = ANALYZE_LIMITER.check(_client_key())
    if not allowed:
        return _rate_limit_response(retry_after)

    if "image" not in request.files:
        return jsonify({"error": "No image file provided in 'image' form field."}), 400

    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "Please select a PNG, JPG, JPEG, or WebP image."}), 400

    raw_bytes = file.read()
    if not COMPUTE_SEMAPHORE.acquire(timeout=10):
        return (
            jsonify({"error": "OCR worker is currently busy. Please retry in a few seconds."}),
            503,
        )

    try:
        result = analyze_image(raw_bytes, uploaded=True)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except RuntimeError:
        return jsonify({"error": "OCR processing failed. Please try another image."}), 500
    except Exception:
        return jsonify({"error": "Unexpected error while analyzing the image."}), 500
    finally:
        COMPUTE_SEMAPHORE.release()

    return jsonify(result)


@app.post("/api/inpaint-region")
def api_inpaint_region():
    allowed, retry_after = INPAINT_LIMITER.check(_client_key())
    if not allowed:
        return _rate_limit_response(retry_after)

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
    if not COMPUTE_SEMAPHORE.acquire(timeout=10):
        return (
            jsonify({"error": "Image processor is currently busy. Please retry shortly."}),
            503,
        )

    try:
        rgb_img, _ = decode_uploaded_image(raw_bytes)
        patch = inpaint_region(rgb_img, x, y, w, h)
        patch.pop("_mask", None)
        patch.pop("_patchBounds", None)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Failed to reconstruct background patch."}), 500
    finally:
        COMPUTE_SEMAPHORE.release()

    return jsonify(patch)


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5741"))
    app.run(host=host, port=port, debug=False, threaded=True)
