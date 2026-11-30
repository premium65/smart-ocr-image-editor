"""Local OCR, visual appearance analysis, OpenCV background inpainting, and financial document detection."""

from __future__ import annotations

import base64
import io
import math
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageOps


def configure_tesseract_binary() -> None:
    """Auto-detect common Windows/macOS Tesseract install locations if not on PATH."""
    if shutil.which("tesseract"):
        return
    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
        Path("/opt/homebrew/bin/tesseract"),
        Path("/usr/local/bin/tesseract"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            pytesseract.pytesseract.tesseract_cmd = str(candidate)
            return


configure_tesseract_binary()

Image.MAX_IMAGE_PIXELS = 25_000_000

MAX_DIMENSION = 5000
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}

FONT_STACKS = {
    "sans-serif": 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif',
    "serif": 'Georgia, "Times New Roman", Times, serif',
    "monospace": '"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace',
}

CURRENCY_RE = re.compile(
    r"(?:^|\s)[-+]?(?:[$€£¥₹]|USD|EUR|GBP|AED|SAR|CAD|AUD|CHF|JPY|INR)\s*\d[\d,]*(?:\.\d{1,2})?(?:\s|$)"
    r"|(?:^|\s)[-+]?\d[\d,]*(?:\.\d{1,2})\s*(?:USD|EUR|GBP|AED|SAR|CAD|AUD|CHF|JPY|INR)(?:\s|$)",
    re.IGNORECASE,
)

LEADING_CURRENCY_RE = re.compile(
    r"^([₹$€£¥]|[*?§¢%#])\s*(\d[\d,]*(?:\.\d{1,2})?)$"
)

EXPLICIT_CURRENCY_SYMBOLS = {"₹", "$", "€", "£", "¥"}

DATE_RE = re.compile(
    r"\b(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}"
    r"|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
    r"|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:,?\s+\d{2,4})?"
    r"|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?(?:\s+\d{2,4})?)\b",
    re.IGNORECASE,
)

TIME_RE = re.compile(
    r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|UTC|GMT|EST|PST|GST)?\b",
    re.IGNORECASE,
)

NUMBER_RE = re.compile(
    r"^(?:[#•*·xX\-\s]*\d[\d\s\-.,:/#%*•]*|[A-Z]{2,5}[-#]\d[\w-]*)$"
)

STRONG_PAYMENT_PHRASES = (
    "payment confirmation",
    "payment successful",
    "payment complete",
    "payment completed",
    "payment received",
    "payment sent",
    "transfer successful",
    "transfer complete",
    "transfer confirmation",
    "bank transfer",
    "wire transfer",
    "transaction id",
    "transaction receipt",
    "transaction confirmation",
    "transaction approved",
    "payment receipt",
    "amount paid",
    "total paid",
    "card ending",
    "apple pay",
    "google pay",
    "paypal",
    "zelle",
    "venmo",
    "cash app",
    "stripe",
    "iban",
    "swift",
    "routing number",
    "account number",
)

FINANCIAL_KEYWORDS = (
    "upi",
    "rupee",
    "rupees",
    "inr",
    "payment",
    "paid",
    "receipt",
    "transaction",
    "transfer",
    "wire",
    "remittance",
    "bank",
    "account",
    "card",
    "visa",
    "mastercard",
    "amex",
    "debit",
    "credit",
    "debited",
    "credited",
    "deposited",
    "withdrawal",
    "balance",
    "settlement",
    "authorization",
    "auth code",
    "merchant",
    "beneficiary",
    "recipient",
    "confirmation",
    "invoice",
    "subtotal",
    "total",
    "fee",
    "reference",
)


@dataclass
class WordBox:
    text: str
    x: float
    y: float
    w: float
    h: float
    conf: float
    block: int
    par: int
    line: int
    source: str

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def cy(self) -> float:
        return self.y + self.h / 2.0


def rgb_to_hex(rgb: np.ndarray | tuple[int, int, int]) -> str:
    r, g, b = [int(np.clip(round(float(c)), 0, 255)) for c in rgb[:3]]
    return f"#{r:02x}{g:02x}{b:02x}"


def encode_png_data_url(rgb_img: np.ndarray) -> str:
    if rgb_img.ndim == 3 and rgb_img.shape[2] == 4:
        bgra = cv2.cvtColor(rgb_img, cv2.COLOR_RGBA2BGRA)
        ok, buf = cv2.imencode(".png", bgra, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    else:
        bgr = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2BGR)
        ok, buf = cv2.imencode(".png", bgr, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    if not ok:
        raise RuntimeError("Failed to encode image patch as PNG")
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def decode_uploaded_image(raw_bytes: bytes) -> tuple[np.ndarray, str]:
    """Safely decode PNG/JPEG/WebP image bytes into an RGB uint8 numpy array."""
    if not raw_bytes:
        raise ValueError("Uploaded file is empty.")

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_FORMATS:
                raise ValueError(
                    f"Unsupported image format '{fmt or 'unknown'}'. Please upload PNG, JPG, JPEG, or WebP."
                )
            img = ImageOps.exif_transpose(img)
            w, h = img.size
            if w <= 0 or h <= 0:
                raise ValueError("Image has invalid dimensions.")
            if w > MAX_DIMENSION or h > MAX_DIMENSION:
                raise ValueError(
                    f"Image dimensions ({w}x{h}) exceed the maximum supported size ({MAX_DIMENSION}x{MAX_DIMENSION})."
                )
            rgb = img.convert("RGB")
            arr = np.array(rgb, dtype=np.uint8)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Unable to read image file: {exc}") from exc

    return arr, fmt


def _box_iou(a: WordBox, b: WordBox) -> float:
    ix1 = max(a.x, b.x)
    iy1 = max(a.y, b.y)
    ix2 = min(a.right, b.right)
    iy2 = min(a.bottom, b.bottom)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    union = a.w * a.h + b.w * b.h - inter
    return inter / union if union > 0 else 0.0


def _box_containment(a: WordBox, b: WordBox) -> float:
    ix1 = max(a.x, b.x)
    iy1 = max(a.y, b.y)
    ix2 = min(a.right, b.right)
    iy2 = min(a.bottom, b.bottom)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    smaller = min(a.w * a.h, b.w * b.h)
    return inter / smaller if smaller > 0 else 0.0


def _run_tesseract_words(
    gray_img: np.ndarray,
    scale: float,
    img_w: int,
    img_h: int,
    psm: int,
    source: str,
) -> list[WordBox]:
    config = f"--oem 3 --psm {psm}"
    data = pytesseract.image_to_data(
        gray_img,
        lang="eng",
        config=config,
        output_type=pytesseract.Output.DICT,
        timeout=20,
    )
    words: list[WordBox] = []
    n = len(data.get("text", []))
    for i in range(n):
        raw_text = (data["text"][i] or "").strip()
        if not raw_text:
            continue
        try:
            conf = float(data["conf"][i])
        except (TypeError, ValueError):
            conf = -1.0

        x = float(data["left"][i]) / scale
        y = float(data["top"][i]) / scale
        w = float(data["width"][i]) / scale
        h = float(data["height"][i]) / scale

        # Unknown leading currency glyphs (like ₹ in eng.traineddata) often drag word confidence down
        is_large_amount_token = bool(
            h >= 20
            and conf >= 0
            and re.match(
                r"^(?:[₹$€£¥*§¢?%#]?\s*\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?|[₹$€£¥*§¢?%#]\s*\d[\d,]*(?:\.\d{1,2})?)$",
                raw_text,
            )
        )

        # Filter obvious OCR noise and tiny graphic shapes (checkmarks, rounded corners)
        alnum_count = sum(ch.isalnum() for ch in raw_text)
        if conf < 32 and not is_large_amount_token:
            continue
        if alnum_count == 0 and conf < 70:
            continue
        if len(raw_text) == 1:
            if not raw_text.isalnum() and raw_text not in "$€£¥%#":
                continue
            if conf < 82:
                continue

        if w < 4 or h < 8 or h > img_h * 0.6 or w > img_w * 0.98:
            continue
        if len(raw_text) == 1 and w <= 13 and h <= 13 and conf < 90:
            continue

        # Clamp to native image bounds
        x = max(0.0, min(x, img_w - 1.0))
        y = max(0.0, min(y, img_h - 1.0))
        w = min(w, img_w - x)
        h = min(h, img_h - y)

        words.append(
            WordBox(
                text=raw_text,
                x=x,
                y=y,
                w=w,
                h=h,
                conf=conf,
                block=int(data["block_num"][i]),
                par=int(data["par_num"][i]),
                line=int(data["line_num"][i]),
                source=source,
            )
        )
    return words


def _region_luminance(rgb_img: np.ndarray, box: WordBox) -> float:
    h_img, w_img = rgb_img.shape[:2]
    pad = 4
    x1 = max(0, int(box.x) - pad)
    y1 = max(0, int(box.y) - pad)
    x2 = min(w_img, int(math.ceil(box.right)) + pad)
    y2 = min(h_img, int(math.ceil(box.bottom)) + pad)
    roi = rgb_img[y1:y2, x1:x2]
    if roi.size == 0:
        return 255.0
    # Sample perimeter pixels for background luminance
    border = np.concatenate(
        [roi[0, :], roi[-1, :], roi[:, 0], roi[:, -1]],
        axis=0,
    )
    lum = 0.299 * border[:, 0] + 0.587 * border[:, 1] + 0.114 * border[:, 2]
    return float(np.median(lum))


def _merge_multipass_words(
    rgb_img: np.ndarray,
    primary_words: list[WordBox],
    secondary_words: list[WordBox],
) -> list[WordBox]:
    merged: list[WordBox] = list(primary_words)
    for cand in secondary_words:
        if cand.conf < 42:
            continue
        overlapped_indices = []
        for idx, existing in enumerate(merged):
            if _box_iou(cand, existing) > 0.30 or _box_containment(cand, existing) > 0.60:
                overlapped_indices.append(idx)

        if not overlapped_indices:
            merged.append(cand)
        else:
            # Replace lower-confidence detections on dark regions when inverted pass wins clearly
            bg_lum = _region_luminance(rgb_img, cand)
            existing_best_conf = max(merged[i].conf for i in overlapped_indices)
            bonus = 10.0 if (cand.source == "inverted" and bg_lum < 120) else 0.0
            if cand.conf + bonus > existing_best_conf + 12.0:
                for i in sorted(overlapped_indices, reverse=True):
                    merged.pop(i)
                merged.append(cand)
    return merged


def _group_words_into_fields(words: list[WordBox]) -> list[list[WordBox]]:
    """Cluster words into visual rows first, sort left-to-right, then split on column gaps.

    This handles descenders/ascenders on the same baseline reliably while keeping
    multi-column layouts (e.g. left label vs right value) cleanly separated.
    """
    if not words:
        return []

    # Step 1: Cluster words into horizontal visual lines by vertical overlap & compatible height
    rows: list[list[WordBox]] = []
    for word in sorted(words, key=lambda w: (w.y, w.x)):
        best_row_idx = -1
        best_overlap = 0.0
        for r_idx, row in enumerate(rows):
            ref_y = float(np.median([w.y for w in row]))
            ref_bottom = float(np.median([w.bottom for w in row]))
            ref_h = max(1.0, ref_bottom - ref_y)
            ref_cy = (ref_y + ref_bottom) / 2.0

            v_overlap = min(ref_bottom, word.bottom) - max(ref_y, word.y)
            min_h = min(ref_h, word.h)
            max_h = max(ref_h, word.h)
            if min_h <= 0:
                continue
            overlap_ratio = v_overlap / min_h
            if overlap_ratio < 0.42:
                continue
            if abs(ref_cy - word.cy) > max_h * 0.55:
                continue
            if max_h / min_h > 1.75:
                continue
            if overlap_ratio > best_overlap:
                best_overlap = overlap_ratio
                best_row_idx = r_idx

        if best_row_idx >= 0:
            rows[best_row_idx].append(word)
        else:
            rows.append([word])

    # Step 2: Within each row, sort strictly left-to-right and split wherever a column gap appears
    groups: list[list[WordBox]] = []
    for row in rows:
        row.sort(key=lambda w: w.x)
        current: list[WordBox] = [row[0]]
        for word in row[1:]:
            prev = current[-1]
            gap = word.x - prev.right
            avg_char_w = (prev.w / max(len(prev.text), 1) + word.w / max(len(word.text), 1)) / 2.0
            line_h = max(prev.h, word.h)
            max_allowed_gap = max(avg_char_w * 2.15, line_h * 0.95, 11.0)

            if CURRENCY_RE.search(word.text) and not CURRENCY_RE.search(prev.text):
                max_allowed_gap = min(max_allowed_gap, max(avg_char_w * 1.4, line_h * 0.65))

            if -line_h * 0.35 <= gap <= max_allowed_gap:
                current.append(word)
            else:
                groups.append(current)
                current = [word]
        groups.append(current)

    # Filter isolated 1-character artifacts (like icon checkmarks or box corners)
    filtered_groups: list[list[WordBox]] = []
    for grp in groups:
        combined = " ".join(w.text for w in grp).strip()
        avg_conf = sum(w.conf for w in grp) / len(grp)
        if len(combined) == 1 and not combined.isdigit() and avg_conf < 90:
            continue
        if len(combined) == 1 and max(w.h for w in grp) <= 13 and avg_conf < 92:
            continue
        filtered_groups.append(grp)

    # Sort final groups in reading order (top-to-bottom, left-to-right)
    def _group_sort_key(grp: list[WordBox]) -> tuple[float, float]:
        min_y = min(w.y for w in grp)
        min_x = min(w.x for w in grp)
        return (round(min_y / 14.0), min_x)

    filtered_groups.sort(key=_group_sort_key)
    return filtered_groups


def classify_field_type(text: str) -> str:
    clean = text.strip()
    if CURRENCY_RE.search(clean):
        return "amount"
    if DATE_RE.search(clean):
        return "date"
    if TIME_RE.search(clean):
        return "time"
    if NUMBER_RE.match(clean) and any(ch.isdigit() for ch in clean):
        return "number"
    return "text"


def detect_financial_document(fields: list[dict[str, Any]], uploaded: bool = True) -> dict[str, Any]:
    """Detect payment/financial signals and enforce fail-closed sample watermarking on uploads."""
    full_text = " ".join(f["text"] for f in fields).lower()
    reasons: list[str] = []

    matched_phrases = [p for p in STRONG_PAYMENT_PHRASES if p in full_text]
    if matched_phrases:
        reasons.append(f"Matched payment/transaction terms: {', '.join(matched_phrases[:4])}")

    matched_keywords = [
        kw for kw in FINANCIAL_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", full_text)
    ]
    amount_fields = [f for f in fields if f["type"] == "amount"]

    if len(matched_keywords) >= 2 and len(amount_fields) >= 1:
        reasons.append(
            f"Detected financial terms ({', '.join(matched_keywords[:4])}) alongside currency amount(s)"
        )
    elif len(matched_keywords) >= 4:
        reasons.append(f"Detected multiple financial terms ({', '.join(matched_keywords[:5])})")

    is_financial = len(reasons) > 0
    # Fail-closed: every uploaded image carries the sample watermark regardless of OCR phrasing/language
    requires_watermark = bool(uploaded or is_financial)
    if requires_watermark and not reasons:
        reasons.append(
            "Uploaded images are automatically marked as samples in previews and exports to prevent forged receipts or confirmations"
        )

    return {
        "isFinancial": is_financial,
        "requiresSampleWatermark": requires_watermark,
        "reasons": reasons,
        "requiredLabel": "SAMPLE — NOT A REAL PAYMENT",
    }


def _sample_border_background(roi_rgb: np.ndarray) -> tuple[np.ndarray, float]:
    h, w = roi_rgb.shape[:2]
    if h < 3 or w < 3:
        med = np.median(roi_rgb.reshape(-1, 3), axis=0)
        return med, 0.0
    ring = max(1, min(3, min(h, w) // 5))
    top = roi_rgb[:ring, :, :].reshape(-1, 3)
    bottom = roi_rgb[h - ring :, :, :].reshape(-1, 3)
    left = roi_rgb[ring : h - ring, :ring, :].reshape(-1, 3)
    right = roi_rgb[ring : h - ring, w - ring :, :].reshape(-1, 3)
    border = np.concatenate([top, bottom, left, right], axis=0).astype(np.float32)
    med = np.median(border, axis=0)
    # Robust std via MAD to avoid stray neighboring text affecting background uniformity
    dists = np.linalg.norm(border - med, axis=1)
    mad = float(np.median(dists)) * 1.4826
    return med, mad


def _build_foreground_mask(roi_rgb: np.ndarray, bg_rgb: np.ndarray) -> np.ndarray:
    """Create a uint8 (0/255) foreground mask of text glyphs against bg_rgb."""
    diff = np.linalg.norm(roi_rgb.astype(np.float32) - bg_rgb.astype(np.float32), axis=2)
    diff_u8 = np.clip(diff / math.sqrt(3.0), 0, 255).astype(np.uint8)
    otsu_val, _ = cv2.threshold(diff_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thresh = max(float(otsu_val) * 0.78, 18.0)
    mask = (diff_u8 >= thresh).astype(np.uint8) * 255
    return mask


def _estimate_font_family(text: str, fg_mask: np.ndarray) -> str:
    clean = text.strip()
    # Monospace cues: transaction codes, SKUs, masked cards, pure hex/numeric codes
    if re.match(r"^(?:[A-Z]{2,5}[-_]\d[\w-]*|[•*·]{4}\s*\d{4}|0x[0-9a-fA-F]+)$", clean):
        return "monospace"

    # Serif heuristic: compare horizontal edge complexity near cap top/bottom vs middle band
    h, w = fg_mask.shape[:2]
    if h >= 14 and w >= 20:
        band = max(2, h // 6)
        top_band = fg_mask[:band, :]
        mid_band = fg_mask[h // 2 - band // 2 : h // 2 + band // 2 + 1, :]
        bot_band = fg_mask[h - band :, :]
        top_density = float(np.mean(top_band > 0))
        mid_density = float(np.mean(mid_band > 0))
        bot_density = float(np.mean(bot_band > 0))
        # Serif fonts often have wider bottom baseline feet than mid-stem width
        if bot_density > mid_density * 1.32 and top_density > mid_density * 1.05 and len(clean) >= 5:
            return "serif"

    return "sans-serif"


def _estimate_font_weight(fg_mask: np.ndarray, tight_h: int) -> int:
    if tight_h <= 0 or np.count_nonzero(fg_mask) < 12:
        return 400
    dist = cv2.distanceTransform((fg_mask > 0).astype(np.uint8), cv2.DIST_L2, 5)
    nonzero = dist[dist > 0]
    if nonzero.size == 0:
        return 400
    # Use upper-mid percentile of distance transform (avoids spikes at stroke intersections like '8')
    stroke_diameter = float(np.percentile(nonzero, 68)) * 2.0
    ratio = stroke_diameter / max(float(tight_h), 1.0)
    if ratio >= 0.165:
        return 700
    if ratio >= 0.125:
        return 600
    if ratio >= 0.095:
        return 500
    return 400


def _sample_stroke_core_color(
    roi_rgb: np.ndarray,
    fg_mask: np.ndarray,
    bg_rgb: np.ndarray,
) -> np.ndarray:
    """Sample true glyph ink color from the interior stroke core, avoiding anti-aliased edge bleed."""
    if np.count_nonzero(fg_mask) < 4:
        lum = 0.299 * bg_rgb[0] + 0.587 * bg_rgb[1] + 0.114 * bg_rgb[2]
        return np.array([255, 255, 255] if lum < 128 else [20, 20, 24], dtype=np.float32)

    dist_tf = cv2.distanceTransform((fg_mask > 0).astype(np.uint8), cv2.DIST_L2, 5)
    max_d = float(np.max(dist_tf))
    # Use deeper stroke core on large glyphs, and full foreground ridge on thin small glyphs
    if max_d >= 2.2:
        core_mask = dist_tf >= max(1.2, max_d * 0.58)
        sample_pixels = roi_rgb[core_mask] if np.count_nonzero(core_mask) >= 8 else roi_rgb[fg_mask > 0]
    else:
        sample_pixels = roi_rgb[fg_mask > 0]

    dists = np.linalg.norm(sample_pixels.astype(np.float32) - bg_rgb.astype(np.float32), axis=1)
    # Top contrast ridge avoids anti-aliased background blending on both thin and bold strokes
    pct = 60 if max_d >= 2.2 else 82
    cutoff = float(np.percentile(dists, pct))
    pure_ink = sample_pixels[dists >= cutoff]
    return np.median(pure_ink if pure_ink.size >= 3 else sample_pixels, axis=0)


def _extract_leading_currency_icon(
    rgb_img: np.ndarray,
    full_box: tuple[int, int, int, int],
    bg_rgb: np.ndarray,
    text: str,
    doc_text_lower: str,
) -> dict[str, Any] | None:
    """Separate and preserve the exact pixel bitmap of a leading currency icon (e.g. ₹, $, €, £).

    Prevents OCR symbol misreads (such as ₹ -> *) and preserves custom currency icons pixel-for-pixel
    when the user edits the numeric amount.
    """
    clean = text.strip()
    m = LEADING_CURRENCY_RE.match(clean)
    dropped_symbol_mode = False
    if m:
        raw_sym, numeric_part = m.group(1), m.group(2)
        is_explicit = raw_sym in EXPLICIT_CURRENCY_SYMBOLS
        looks_like_money = (
            "," in numeric_part
            or "." in numeric_part
            or any(
                kw in doc_text_lower
                for kw in ("rupee", "rupees", "inr", "upi", "paid", "payment", "total", "amount", "price", "transfer", "@ybl", "@ok", "@paytm")
            )
        )
        if not is_explicit and not looks_like_money:
            return None
    elif re.match(r"^\d[\d,]*(?:\.\d{1,2})?$", clean):
        # Case 2: Tesseract dropped an unrecognized leading currency icon (e.g. ₹) from the text string
        # while still including the icon's pixels inside the OCR bounding box.
        raw_sym = ""
        numeric_part = clean
        is_explicit = False
        dropped_symbol_mode = True
    else:
        return None

    fx, fy, fw, fh = full_box
    roi = rgb_img[fy : fy + fh, fx : fx + fw]
    fg_mask = _build_foreground_mask(roi, bg_rgb)
    col_ink = np.sum(fg_mask > 0, axis=0)
    if col_ink.size < 10:
        return None

    # Identify distinct horizontal ink runs (separated by empty columns)
    runs: list[tuple[int, int]] = []
    in_run = False
    run_start = 0
    for cx in range(fw):
        if col_ink[cx] > 0 and not in_run:
            in_run = True
            run_start = cx
        elif col_ink[cx] == 0 and in_run:
            in_run = False
            runs.append((run_start, cx - 1))
    if in_run:
        runs.append((run_start, fw - 1))

    if len(runs) < 2:
        return None

    if dropped_symbol_mode:
        # Must have strictly more ink runs than transcribed numeric characters (1 extra leading icon run)
        expected_digit_runs = len(numeric_part.replace(" ", ""))
        if len(runs) != expected_digit_runs + 1:
            return None

    icon_start, icon_end = runs[0]
    digits_start = runs[1][0]

    # Ensure icon width is reasonable (not spanning the whole number)
    if icon_end >= int(fw * 0.45):
        return None

    if digits_start >= fw - 3:
        return None

    # Compute tight vertical bounds for icon and digits independently
    icon_mask = fg_mask[:, icon_start : icon_end + 1]
    iy, ix = np.where(icon_mask > 0)
    digits_mask = fg_mask[:, digits_start:]
    dy, dx = np.where(digits_mask > 0)
    if iy.size < 6 or dy.size < 8:
        return None

    ic_x1 = fx + icon_start + int(ix.min())
    ic_y1 = fy + int(iy.min())
    ic_x2 = fx + icon_start + int(ix.max()) + 1
    ic_y2 = fy + int(iy.max()) + 1

    dg_x1 = fx + digits_start + int(dx.min())
    dg_y1 = fy + int(dy.min())
    dg_x2 = fx + digits_start + int(dx.max()) + 1
    dg_y2 = fy + int(dy.max()) + 1

    # Build clean RGBA transparent sprite of the original currency icon (1px padding for crisp AA edges)
    img_h, img_w = rgb_img.shape[:2]
    sx1 = max(0, ic_x1 - 1)
    sy1 = max(0, ic_y1 - 1)
    sx2 = min(img_w, ic_x2 + 1)
    sy2 = min(img_h, ic_y2 + 1)

    sprite_rgb = rgb_img[sy1:sy2, sx1:sx2].astype(np.float32)
    diff = np.linalg.norm(sprite_rgb - bg_rgb.astype(np.float32), axis=2)
    # Normalize alpha smoothly from background distance and un-premultiply edges for crisp compositing
    max_diff = max(float(np.percentile(diff, 96)), 35.0)
    low_cut = max(14.0, max_diff * 0.12)
    high_cut = max(low_cut + 12.0, max_diff * 0.58)
    alpha = np.clip((diff - low_cut) / (high_cut - low_cut), 0.0, 1.0)
    safe_alpha = np.where(alpha > 0.08, alpha, 1.0)[..., None]
    unpremul_rgb = np.where(
        (alpha > 0.08)[..., None],
        np.clip((sprite_rgb - (1.0 - alpha[..., None]) * bg_rgb.astype(np.float32)) / safe_alpha, 0, 255),
        sprite_rgb,
    )
    rgba = np.dstack([unpremul_rgb, alpha * 255.0]).astype(np.uint8)

    normalized_sym = raw_sym
    if not is_explicit:
        if any(kw in doc_text_lower for kw in ("rupee", "rupees", "inr", "@ybl", "@ok", "@paytm")):
            normalized_sym = "₹"
        else:
            normalized_sym = ""

    return {
        "numericText": numeric_part,
        "digitsBox": {
            "x": dg_x1,
            "y": dg_y1,
            "width": max(1, dg_x2 - dg_x1),
            "height": max(1, dg_y2 - dg_y1),
        },
        "icon": {
            "symbol": normalized_sym,
            "dataUrl": encode_png_data_url(rgba),
            "width": int(sx2 - sx1),
            "height": int(sy2 - sy1),
            "gap": max(1, int(dg_x1 - sx2)),
            "offsetY": int(sy1 - dg_y1),
        },
    }


def _measure_cap_metrics(m_fg: np.ndarray, text: str) -> dict[str, Any] | None:
    """Measure exact cap/digit height, baseline offset, and cap-band ink density directly from pixels.

    Excludes descenders (such as commas, g, j, p, q, y) so font size and weight calibration match
    the real digit/letter height accurately across fonts with different descender lengths.
    """
    h, w = m_fg.shape[:2]
    has_cap_or_digit = any(ch.isupper() or ch.isdigit() or ch in "bdfhklt" for ch in text)
    if not has_cap_or_digit or h < 8 or w < 6:
        return None

    col_ink = np.sum(m_fg > 0, axis=0)
    runs: list[tuple[int, int]] = []
    in_run = False
    start = 0
    for cx in range(w):
        if col_ink[cx] > 0 and not in_run:
            in_run = True
            start = cx
        elif col_ink[cx] == 0 and in_run:
            in_run = False
            runs.append((start, cx - 1))
    if in_run:
        runs.append((start, w - 1))

    tall_runs: list[tuple[int, int, int]] = []
    for rx1, rx2 in runs:
        ys = np.where(m_fg[:, rx1 : rx2 + 1] > 0)[0]
        if ys.size < 4:
            continue
        ry1, ry2 = int(ys.min()), int(ys.max())
        rh = ry2 - ry1 + 1
        if rh >= max(4, int(h * 0.42)):
            tall_runs.append((ry1, ry2, rh))

    if not tall_runs:
        return None

    min_top = min(r[0] for r in tall_runs)
    top_tol = max(1, int(round(h * 0.08)))
    cap_runs = [r for r in tall_runs if r[0] <= min_top + top_tol]
    if not cap_runs:
        cap_runs = tall_runs

    cap_top = int(round(float(np.percentile([r[0] for r in cap_runs], 25))))
    cap_bot = int(round(float(np.percentile([r[1] for r in cap_runs], 45))))
    cap_h = max(6, cap_bot - cap_top + 1)

    band = m_fg[cap_top : cap_bot + 1, :]
    ink_density = float(np.mean(band > 0)) if band.size > 0 else 0.0

    return {
        "capTopOffset": cap_top,
        "capHeight": cap_h,
        "baselineOffset": cap_bot + 1,
        "inkDensity": round(ink_density, 4),
    }


def _estimate_font_size(
    text: str,
    tight_h: int,
    box_h: int,
    cap_height: int | None = None,
) -> int:
    if cap_height is not None and cap_height >= 8:
        est = float(cap_height) / 0.72
        return max(10, int(round(est)))

    h_ref = tight_h if tight_h >= 7 else box_h
    has_descender = any(ch in "gjpqy$,()Q" for ch in text)
    has_ascender_or_upper = any(ch.isupper() or ch.isdigit() or ch in "bdfhklt!$€£¥/#" for ch in text)

    if has_ascender_or_upper and has_descender:
        est = h_ref / 0.92
    elif has_ascender_or_upper:
        est = h_ref / 0.74
    elif has_descender:
        est = h_ref / 0.74
    else:
        est = h_ref / 0.56

    # Keep estimate well-bounded relative to OCR box height
    est = max(float(box_h) * 0.78, min(est, float(box_h) * 1.32))
    return max(10, int(round(est)))


def _refine_alignments(fields: list[dict[str, Any]], img_w: int) -> None:
    """Detect column-level left/right alignment before falling back to centered heuristic."""
    boxes = [f.get("fullBox") or f["box"] for f in fields]
    left_edges = [b["x"] for b in boxes]
    right_edges = [b["x"] + b["width"] for b in boxes]

    for idx, field in enumerate(fields):
        b = boxes[idx]
        x = b["x"]
        w = b["width"]
        right = x + w
        left_peers = sum(1 for j, lx in enumerate(left_edges) if j != idx and abs(lx - x) <= 8)
        right_peers = sum(1 for j, rx in enumerate(right_edges) if j != idx and abs(rx - right) <= 8)

        center = x + w / 2.0
        is_centered = (
            abs(center - img_w / 2.0) <= img_w * 0.055
            and x > img_w * 0.12
            and (img_w - right) > img_w * 0.12
        )

        if left_peers >= 2 and left_peers >= right_peers:
            field["style"]["align"] = "left"
        elif right_peers >= 2 and right_peers > left_peers:
            field["style"]["align"] = "right"
        elif is_centered:
            field["style"]["align"] = "center"
        elif x > img_w * 0.45 and (img_w - right) < img_w * 0.16:
            field["style"]["align"] = "right"
        else:
            field["style"]["align"] = "left"


def inpaint_region(
    rgb_img: np.ndarray,
    x: int,
    y: int,
    w: int,
    h: int,
) -> dict[str, Any]:
    """Reconstruct a clean text-free background patch for a single region using OpenCV Telea inpainting."""
    img_h, img_w = rgb_img.shape[:2]
    pad = max(5, min(14, int(round(h * 0.25))))
    px1 = max(0, x - pad)
    py1 = max(0, y - pad)
    px2 = min(img_w, x + w + pad)
    py2 = min(img_h, y + h + pad)

    patch_rgb = rgb_img[py1:py2, px1:px2]
    bg_rgb, bg_mad = _sample_border_background(patch_rgb)

    # Mask only inside the inner text box (plus tiny margin) so outer border pixels stay pure background reference
    inner_pad = max(2, min(4, pad - 2))
    ix1 = max(1, (x - px1) - inner_pad)
    iy1 = max(1, (y - py1) - inner_pad)
    ix2 = min(patch_rgb.shape[1] - 1, (x + w - px1) + inner_pad)
    iy2 = min(patch_rgb.shape[0] - 1, (y + h - py1) + inner_pad)

    mask = np.zeros(patch_rgb.shape[:2], dtype=np.uint8)
    if ix2 > ix1 and iy2 > iy1:
        sub_rgb = patch_rgb[iy1:iy2, ix1:ix2]
        sub_fg = _build_foreground_mask(sub_rgb, bg_rgb)
        # Dilate foreground mask to capture anti-aliased glyph halos completely
        k_size = 5 if h >= 24 else 3
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_size, k_size))
        sub_fg = cv2.dilate(sub_fg, kernel, iterations=2)
        mask[iy1:iy2, ix1:ix2] = sub_fg

    if np.count_nonzero(mask) == 0 and ix2 > ix1 and iy2 > iy1:
        mask[iy1:iy2, ix1:ix2] = 255

    patch_bgr = cv2.cvtColor(patch_rgb, cv2.COLOR_RGB2BGR)
    inpainted_bgr = cv2.inpaint(patch_bgr, mask, inpaintRadius=4, flags=cv2.INPAINT_TELEA)
    inpainted_rgb = cv2.cvtColor(inpainted_bgr, cv2.COLOR_BGR2RGB)

    # If the background around the box is virtually flat, softly normalize masked interior to prevent ghosting
    if bg_mad < 4.5:
        solid = np.full_like(inpainted_rgb, np.clip(np.round(bg_rgb), 0, 255).astype(np.uint8))
        alpha = (cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (5, 5), 0))[..., None]
        inpainted_rgb = np.clip(
            inpainted_rgb.astype(np.float32) * (1.0 - alpha * 0.85)
            + solid.astype(np.float32) * (alpha * 0.85),
            0,
            255,
        ).astype(np.uint8)

    return {
        "patchBox": {
            "x": int(px1),
            "y": int(py1),
            "width": int(px2 - px1),
            "height": int(py2 - py1),
        },
        "patchDataUrl": encode_png_data_url(inpainted_rgb),
        "backgroundColor": rgb_to_hex(bg_rgb),
        "backgroundUniform": bool(bg_mad < 6.0),
        "_mask": mask,
        "_patchBounds": (px1, py1, px2, py2),
    }


def _analyze_field_appearance(
    rgb_img: np.ndarray,
    group: list[WordBox],
    index: int,
    doc_text_lower: str = "",
) -> tuple[dict[str, Any], np.ndarray, tuple[int, int, int, int]]:
    img_h, img_w = rgb_img.shape[:2]
    text = " ".join(w.text for w in group).strip()
    x1 = max(0, int(math.floor(min(w.x for w in group))))
    y1 = max(0, int(math.floor(min(w.y for w in group))))
    x2 = min(img_w, int(math.ceil(max(w.right for w in group))))
    y2 = min(img_h, int(math.ceil(max(w.bottom for w in group))))
    w = max(1, x2 - x1)
    h = max(1, y2 - y1)
    avg_conf = sum(wb.conf for wb in group) / len(group)

    # Extract box with small margin for appearance sampling
    margin = 4
    mx1 = max(0, x1 - margin)
    my1 = max(0, y1 - margin)
    mx2 = min(img_w, x2 + margin)
    my2 = min(img_h, y2 + margin)
    roi_with_border = rgb_img[my1:my2, mx1:mx2]
    bg_rgb, _ = _sample_border_background(roi_with_border)

    inner_roi = rgb_img[y1:y2, x1:x2]
    fg_mask = _build_foreground_mask(inner_roi, bg_rgb)

    # Extract tight ink bounds inside the OCR box
    ys, xs = np.where(fg_mask > 0)
    if ys.size >= 8:
        tight_x = int(x1 + xs.min())
        tight_y = int(y1 + ys.min())
        tight_w = max(1, int(xs.max() - xs.min() + 1))
        tight_h = max(1, int(ys.max() - ys.min() + 1))
    else:
        tight_x, tight_y, tight_w, tight_h = x1, y1, w, h

    # Check if this field has a leading currency icon (e.g. ₹, $, €, £ or misread * before money digits)
    currency_split = _extract_leading_currency_icon(
        rgb_img,
        (tight_x, tight_y, tight_w, tight_h),
        bg_rgb,
        text,
        doc_text_lower,
    )

    full_box = {
        "x": tight_x,
        "y": tight_y,
        "width": tight_w,
        "height": tight_h,
    }

    if currency_split is not None:
        editable_text = currency_split["numericText"]
        measure_box = currency_split["digitsBox"]
        currency_icon = currency_split["icon"]
        field_type = "amount"
        m_roi = rgb_img[
            measure_box["y"] : measure_box["y"] + measure_box["height"],
            measure_box["x"] : measure_box["x"] + measure_box["width"],
        ]
        m_fg = _build_foreground_mask(m_roi, bg_rgb)
    else:
        editable_text = text
        measure_box = full_box
        currency_icon = None
        field_type = classify_field_type(text)
        m_roi = rgb_img[
            measure_box["y"] : measure_box["y"] + measure_box["height"],
            measure_box["x"] : measure_box["x"] + measure_box["width"],
        ]
        m_fg = _build_foreground_mask(m_roi, bg_rgb)

    cap_metrics = _measure_cap_metrics(m_fg, editable_text)
    ref_cap_h = cap_metrics["capHeight"] if cap_metrics else measure_box["height"]
    text_rgb = _sample_stroke_core_color(m_roi, m_fg, bg_rgb)
    font_size = _estimate_font_size(
        editable_text,
        measure_box["height"],
        measure_box["height"],
        cap_height=cap_metrics["capHeight"] if cap_metrics else None,
    )
    font_weight = _estimate_font_weight(m_fg, ref_cap_h)
    font_family = _estimate_font_family(editable_text, m_fg)

    # Inpaint the FULL original region (including icon slot if present) so editing width cleanly shifts both
    patch_info = inpaint_region(rgb_img, tight_x, tight_y, tight_w, tight_h)
    patch_mask = patch_info.pop("_mask")
    patch_bounds = patch_info.pop("_patchBounds")

    field = {
        "id": f"field-{index + 1}",
        "text": editable_text,
        "originalText": editable_text,
        "type": field_type,
        "confidence": round(avg_conf, 1),
        "box": measure_box,
        "fullBox": full_box,
        "capMetrics": cap_metrics,
        "currencyIcon": currency_icon,
        "style": {
            "fontFamily": font_family,
            "fontStack": FONT_STACKS[font_family],
            "fontSize": font_size,
            "fontWeight": font_weight,
            "color": rgb_to_hex(text_rgb),
            "backgroundColor": patch_info["backgroundColor"],
            "backgroundUniform": patch_info["backgroundUniform"],
            "align": "left",
            "letterSpacing": 0,
        },
        "patchBox": patch_info["patchBox"],
        "patchDataUrl": patch_info["patchDataUrl"],
    }
    return field, patch_mask, patch_bounds


def analyze_image(raw_bytes: bytes, uploaded: bool = True) -> dict[str, Any]:
    """Run full local OCR + visual appearance analysis + OpenCV background reconstruction."""
    rgb_img, fmt = decode_uploaded_image(raw_bytes)
    img_h, img_w = rgb_img.shape[:2]

    # Upscale moderate/small images for sharper Tesseract glyph recognition
    scale = 2.0 if max(img_w, img_h) <= 1400 else 1.0
    gray = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2GRAY)
    if scale != 1.0:
        gray_proc = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    else:
        gray_proc = gray

    # Pass 1: Standard layout OCR (great for cards, receipts, tables, paragraphs)
    words_p3 = _run_tesseract_words(gray_proc, scale, img_w, img_h, psm=3, source="standard")
    # Pass 2: Sparse text OCR (catches badges, headers, isolated labels)
    words_p11 = _run_tesseract_words(gray_proc, scale, img_w, img_h, psm=11, source="sparse")
    merged = _merge_multipass_words(rgb_img, words_p3, words_p11)

    # Pass 3: Inverted grayscale for light text on dark banners / dark-mode designs
    inv_gray = cv2.bitwise_not(gray_proc)
    words_inv = _run_tesseract_words(inv_gray, scale, img_w, img_h, psm=11, source="inverted")
    merged = _merge_multipass_words(rgb_img, merged, words_inv)

    groups = _group_words_into_fields(merged)

    doc_text_lower = " ".join(" ".join(w.text for w in grp) for grp in groups).lower()
    fields: list[dict[str, Any]] = []
    global_mask = np.zeros((img_h, img_w), dtype=np.uint8)

    for idx, grp in enumerate(groups):
        field, patch_mask, (px1, py1, px2, py2) = _analyze_field_appearance(
            rgb_img, grp, idx, doc_text_lower=doc_text_lower
        )
        fields.append(field)
        global_mask[py1:py2, px1:px2] = np.maximum(global_mask[py1:py2, px1:px2], patch_mask)

    _refine_alignments(fields, img_w)

    # Generate full text-free base image for clean editable HTML export (zero duplicate text behind layers)
    if np.count_nonzero(global_mask) > 0:
        bgr_full = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2BGR)
        clean_bgr = cv2.inpaint(bgr_full, global_mask, inpaintRadius=4, flags=cv2.INPAINT_TELEA)
        clean_rgb = cv2.cvtColor(clean_bgr, cv2.COLOR_BGR2RGB)
    else:
        clean_rgb = rgb_img

    financial = detect_financial_document(fields, uploaded=uploaded)

    return {
        "width": img_w,
        "height": img_h,
        "format": fmt,
        "engine": {
            "ocr": f"Local Tesseract {pytesseract.get_tesseract_version()}",
            "imageProcessing": f"OpenCV {cv2.__version__}",
        },
        "fields": fields,
        "cleanBaseDataUrl": encode_png_data_url(clean_rgb),
        "financialDetection": financial,
    }
