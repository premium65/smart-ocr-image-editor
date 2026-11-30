# Smart OCR Image Editor

An HTML5 + Python/Flask visual editor that detects existing text and numbers in uploaded images using local Tesseract OCR and OpenCV, analyzes original typography and background appearance, and makes each field editable directly inside the image without duplicate text overlays.

## Key Capabilities

- **Instant Upload & Local OCR**: Drag-and-drop, browse, or paste (`Ctrl+V`) PNG, JPG, JPEG, or WebP images. The image renders immediately at native resolution while local Tesseract OCR + OpenCV automatically scans text, numbers, dates, times, and currency amounts.
- **Appearance Matching & Clean Background Reconstruction**: Samples original foreground ink color, estimates font size, weight, family style, and alignment, and reconstructs a text-free background patch for each field using OpenCV Telea inpainting (`cv2.inpaint`). Unmodified fields keep the untouched original pixels; modified fields cleanly replace only the original glyphs with zero duplicate text.
- **Interactive Editing Workspace**: Click any text directly on the image or edit inline in the Recognized Fields panel, filter by field type (`All`, `Amounts`, `Dates & Times`, `Numbers`, `Text`), adjust font/size/weight/color/alignment/position, add manual text regions, and toggle guides or original-vs-edited comparison.
- **Full History Controls**: Supports Undo (`Ctrl+Z`), Redo (`Ctrl+Shift+Z` / `Ctrl+Y`), single-field reset, and full Reset.
- **Native-Resolution Exports**: Export edited designs as lossless **PNG**, high-quality **JPG**, or self-contained **Editable HTML** with a clean inpainted base image and `contenteditable` positioned layers.
- **Financial / Payment Design Protection**: Payment confirmation and financial transaction designs are automatically detected and remain visibly marked **`SAMPLE — NOT A REAL PAYMENT`** across live previews and all PNG, JPG, and HTML exports.

## Local Setup & Run

### Prerequisites

- Python 3.10+
- Local [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (`tesseract` available on `PATH`)
  - Ubuntu/Debian: `sudo apt-get install tesseract-ocr tesseract-ocr-eng`
  - macOS: `brew install tesseract`

### Install & Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

By default, the local server starts on `http://127.0.0.1:5741` (override with `PORT=<port> python app.py`). Because Flask serves the frontend and `/api/*` endpoints from the same origin, local OCR runs without external downloads or cross-origin fetch errors.

### Run Tests

```bash
pytest -v
```

### Regenerate Sample Designs

```bash
python generate_samples.py
```
