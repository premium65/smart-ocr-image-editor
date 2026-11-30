(() => {
  "use strict";

  const FONT_STACKS = {
    "sans-serif":
      'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif',
    serif: 'Georgia, "Times New Roman", Times, serif',
    monospace:
      '"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace',
  };

  const REQUIRED_WATERMARK_TEXT = "SAMPLE — NOT A REAL PAYMENT";

  const STRONG_PAYMENT_PHRASES = [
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
  ];

  const FINANCIAL_KEYWORDS = [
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
    "merchant",
    "beneficiary",
    "recipient",
    "confirmation",
    "invoice",
    "subtotal",
    "total",
    "fee",
    "reference",
  ];

  const CURRENCY_RE =
    /(?:^|\s)[-+]?(?:[$€£¥₹]|USD|EUR|GBP|AED|SAR|CAD|AUD|CHF|JPY|INR)\s*\d[\d,]*(?:\.\d{1,2})?(?:\s|$)|(?:^|\s)[-+]?\d[\d,]*(?:\.\d{1,2})\s*(?:USD|EUR|GBP|AED|SAR|CAD|AUD|CHF|JPY|INR)(?:\s|$)/i;
  const DATE_RE =
    /\b(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:,?\s+\d{2,4})?|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?(?:\s+\d{2,4})?)\b/i;
  const TIME_RE = /\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|UTC|GMT|EST|PST|GST)?\b/i;
  const NUMBER_RE = /^(?:[#•*·xX\-\s]*\d[\d\s\-.,:/#%*•]*|[A-Z]{2,5}[-#]\d[\w-]*)$/;

  // Application State
  const state = {
    backendAvailable: false,
    engineLabel: "Checking local OCR…",
    file: null,
    fileName: "",
    imageEl: null,
    width: 0,
    height: 0,
    cleanBaseDataUrl: null,
    isUserUpload: false,
    serverRequiresWatermark: false,
    serverFinancial: false,
    financialReasons: [],
    fields: [],
    initialFields: [],
    patchImages: new Map(),
    selectedFieldId: null,
    hoveredFieldId: null,
    filterType: "all",
    searchQuery: "",
    showGuides: true,
    compareOriginal: false,
    drawMode: false,
    drawStart: null,
    drawCurrent: null,
    zoom: 1,
    fitZoom: 1,
    history: [],
    historyIndex: -1,
    historyTimer: null,
    isScanning: false,
  };

  // DOM References
  const el = {
    engineStatus: document.getElementById("engineStatus"),
    fileInput: document.getElementById("fileInput"),
    uploadBtn: document.getElementById("uploadBtn"),
    dropzoneBrowseBtn: document.getElementById("dropzoneBrowseBtn"),
    dropzone: document.getElementById("dropzone"),
    undoBtn: document.getElementById("undoBtn"),
    redoBtn: document.getElementById("redoBtn"),
    resetAllBtn: document.getElementById("resetAllBtn"),
    toggleGuidesBtn: document.getElementById("toggleGuidesBtn"),
    compareBtn: document.getElementById("compareBtn"),
    addRegionBtn: document.getElementById("addRegionBtn"),
    exportPngBtn: document.getElementById("exportPngBtn"),
    exportJpgBtn: document.getElementById("exportJpgBtn"),
    exportHtmlBtn: document.getElementById("exportHtmlBtn"),
    saveChangesBtn: document.getElementById("saveChangesBtn"),
    saveChangesLabel: document.getElementById("saveChangesLabel"),
    saveChangesBar: document.getElementById("saveChangesBar"),
    saveChangesCount: document.getElementById("saveChangesCount"),
    sidebarSaveBtn: document.getElementById("sidebarSaveBtn"),
    alertBanner: document.getElementById("alertBanner"),
    alertMessage: document.getElementById("alertMessage"),
    alertDismiss: document.getElementById("alertDismiss"),
    stageBar: document.getElementById("stageBar"),
    fileNameLabel: document.getElementById("fileNameLabel"),
    dimensionsLabel: document.getElementById("dimensionsLabel"),
    fieldStatsLabel: document.getElementById("fieldStatsLabel"),
    financialBadge: document.getElementById("financialBadge"),
    rescanBtn: document.getElementById("rescanBtn"),
    zoomOutBtn: document.getElementById("zoomOutBtn"),
    zoomFitBtn: document.getElementById("zoomFitBtn"),
    zoomInBtn: document.getElementById("zoomInBtn"),
    zoomLabel: document.getElementById("zoomLabel"),
    emptyState: document.getElementById("emptyState"),
    canvasViewport: document.getElementById("canvasViewport"),
    canvasContainer: document.getElementById("canvasContainer"),
    canvas: document.getElementById("editorCanvas"),
    inlineCanvasInput: document.getElementById("inlineCanvasInput"),
    compareBadge: document.getElementById("compareBadge"),
    drawModeHint: document.getElementById("drawModeHint"),
    scanOverlay: document.getElementById("scanOverlay"),
    scanTitle: document.getElementById("scanTitle"),
    scanDetail: document.getElementById("scanDetail"),
    fieldsCountBadge: document.getElementById("fieldsCountBadge"),
    fieldSearchInput: document.getElementById("fieldSearchInput"),
    typeFilterBar: document.getElementById("typeFilterBar"),
    fieldsList: document.getElementById("fieldsList"),
    inspectorPanel: document.getElementById("inspectorPanel"),
    inspectorMeta: document.getElementById("inspectorMeta"),
    resetFieldBtn: document.getElementById("resetFieldBtn"),
    propText: document.getElementById("propText"),
    propFontFamily: document.getElementById("propFontFamily"),
    propFontWeight: document.getElementById("propFontWeight"),
    propFontSize: document.getElementById("propFontSize"),
    propColor: document.getElementById("propColor"),
    propColorHex: document.getElementById("propColorHex"),
    propAlignGroup: document.getElementById("propAlignGroup"),
    propBgMode: document.getElementById("propBgMode"),
    propOffsetX: document.getElementById("propOffsetX"),
    propOffsetY: document.getElementById("propOffsetY"),
    solidBgRow: document.getElementById("solidBgRow"),
    propBgColor: document.getElementById("propBgColor"),
    propBgColorHex: document.getElementById("propBgColorHex"),
    financialNotice: document.getElementById("financialNotice"),
    financialReason: document.getElementById("financialReason"),
  };

  const ctx = el.canvas.getContext("2d");

  // ---------- Utility Helpers ----------

  function showAlert(message, type = "error") {
    el.alertMessage.textContent = message;
    el.alertBanner.classList.remove("hidden", "info");
    if (type === "info") {
      el.alertBanner.classList.add("info");
    }
  }

  function hideAlert() {
    el.alertBanner.classList.add("hidden");
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function sanitizeFilenameBase(name) {
    const stripped = String(name || "edited-design")
      .replace(/\.[^.]+$/, "")
      .replace(/[^a-zA-Z0-9._-]+/g, "-")
      .replace(/^-+|-+$/g, "");
    return stripped || "edited-design";
  }

  function classifyFieldType(text) {
    const clean = String(text || "").trim();
    if (CURRENCY_RE.test(clean)) return "amount";
    if (DATE_RE.test(clean)) return "date";
    if (TIME_RE.test(clean)) return "time";
    if (NUMBER_RE.test(clean) && /\d/.test(clean)) return "number";
    return "text";
  }

  function loadImageFromSrc(src) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error("Could not decode image."));
      img.src = src;
    });
  }

  function cloneFieldsForHistory(fields) {
    return fields.map((f) => ({
      id: f.id,
      text: f.text,
      originalText: f.originalText,
      type: f.type,
      confidence: f.confidence,
      manual: Boolean(f.manual),
      box: { ...f.box },
      fullBox: f.fullBox ? { ...f.fullBox } : { ...f.box },
      capMetrics: f.capMetrics ? { ...f.capMetrics } : null,
      currencyIcon: f.currencyIcon ? { ...f.currencyIcon } : null,
      patchBox: f.patchBox ? { ...f.patchBox } : null,
      patchDataUrl: f.patchDataUrl || null,
      offsetX: f.offsetX,
      offsetY: f.offsetY,
      bgMode: f.bgMode,
      style: { ...f.style },
      originalStyle: { ...f.originalStyle },
    }));
  }

  function isFieldModified(field) {
    if (field.manual) return true;
    if (field.text !== field.originalText) return true;
    if (field.offsetX !== 0 || field.offsetY !== 0) return true;
    if (field.bgMode !== "inpaint") return true;
    const s = field.style;
    const o = field.originalStyle;
    return (
      s.fontFamily !== o.fontFamily ||
      Math.abs(Number(s.fontSize) - Number(o.fontSize)) > 0.05 ||
      s.fontWeight !== o.fontWeight ||
      s.color.toLowerCase() !== o.color.toLowerCase() ||
      s.align !== o.align ||
      s.backgroundColor.toLowerCase() !== o.backgroundColor.toLowerCase()
    );
  }

  function evaluateFinancialProtection() {
    // Fail-closed: every user-uploaded image is always visibly marked in previews and exports
    // so receipts, transfers, or confirmations in any language or layout cannot bypass watermarking.
    if (state.isUserUpload || state.serverRequiresWatermark || state.serverFinancial) {
      return {
        isFinancial: true,
        reasons: state.financialReasons.length
          ? state.financialReasons
          : [
              "Uploaded images remain visibly marked as samples in previews and exports to prevent forged receipts or confirmations.",
            ],
      };
    }
    const combined = state.fields
      .map((f) => `${f.originalText} ${f.text}`)
      .join(" ")
      .toLowerCase();

    const matchedPhrases = STRONG_PAYMENT_PHRASES.filter((p) => combined.includes(p));
    if (matchedPhrases.length > 0) {
      return {
        isFinancial: true,
        reasons: [`Matched payment/transaction terms: ${matchedPhrases.slice(0, 4).join(", ")}`],
      };
    }

    const matchedKeywords = FINANCIAL_KEYWORDS.filter((kw) =>
      new RegExp(`\\b${kw}\\b`, "i").test(combined)
    );
    const hasAmount = state.fields.some((f) => f.type === "amount" || CURRENCY_RE.test(f.text));

    if ((matchedKeywords.length >= 2 && hasAmount) || matchedKeywords.length >= 4) {
      return {
        isFinancial: true,
        reasons: [`Detected financial design terms (${matchedKeywords.slice(0, 4).join(", ")})`],
      };
    }
    return { isFinancial: false, reasons: [] };
  }

  // ---------- History (Undo / Redo / Reset) ----------

  function pushHistory(immediate = true) {
    const commit = () => {
      const snapshot = cloneFieldsForHistory(state.fields);
      if (state.historyIndex < state.history.length - 1) {
        state.history = state.history.slice(0, state.historyIndex + 1);
      }
      state.history.push(snapshot);
      if (state.history.length > 80) {
        state.history.shift();
      }
      state.historyIndex = state.history.length - 1;
      updateToolbarState();
    };

    if (state.historyTimer) {
      clearTimeout(state.historyTimer);
      state.historyTimer = null;
    }
    if (immediate) {
      commit();
    } else {
      state.historyTimer = setTimeout(commit, 320);
    }
  }

  function restoreHistorySnapshot(snapshot) {
    state.fields = cloneFieldsForHistory(snapshot);
    if (
      state.selectedFieldId &&
      !state.fields.some((f) => f.id === state.selectedFieldId)
    ) {
      state.selectedFieldId = null;
    }
    preloadPatches(state.fields).then(() => {
      renderAll();
    });
  }

  function undo() {
    if (state.historyIndex <= 0) return;
    if (state.historyTimer) {
      clearTimeout(state.historyTimer);
      state.historyTimer = null;
    }
    state.historyIndex -= 1;
    restoreHistorySnapshot(state.history[state.historyIndex]);
  }

  function redo() {
    if (state.historyIndex >= state.history.length - 1) return;
    state.historyIndex += 1;
    restoreHistorySnapshot(state.history[state.historyIndex]);
  }

  function resetAllFields() {
    if (!state.initialFields.length && !state.fields.length) return;
    state.fields = cloneFieldsForHistory(state.initialFields);
    if (
      state.selectedFieldId &&
      !state.fields.some((f) => f.id === state.selectedFieldId)
    ) {
      state.selectedFieldId = null;
    }
    pushHistory(true);
    renderAll();
  }

  // ---------- Backend Health & OCR Analysis ----------

  async function checkBackendHealth() {
    try {
      const resp = await fetch("/api/health", { cache: "no-store" });
      if (!resp.ok) throw new Error("Health endpoint unavailable");
      const data = await resp.json();
      if (data && data.mode === "local-python") {
        state.backendAvailable = true;
        state.engineLabel = `Local Tesseract ${data.tesseract} · OpenCV ${data.opencv}`;
        el.engineStatus.textContent = state.engineLabel;
        el.engineStatus.className = "engine-pill engine-local";
        return;
      }
      throw new Error("Unexpected response");
    } catch {
      state.backendAvailable = false;
      state.engineLabel = "Static Preview Mode (Samples + Manual Regions)";
      el.engineStatus.textContent = state.engineLabel;
      el.engineStatus.className = "engine-pill engine-static";
    }
  }

  async function preloadPatches(fields) {
    const tasks = [];
    for (const field of fields) {
      if (field.patchDataUrl && !state.patchImages.has(field.patchDataUrl)) {
        tasks.push(
          loadImageFromSrc(field.patchDataUrl)
            .then((img) => state.patchImages.set(field.patchDataUrl, img))
            .catch(() => {})
        );
      }
      const iconUrl = field.currencyIcon?.dataUrl;
      if (iconUrl && !state.patchImages.has(iconUrl)) {
        tasks.push(
          loadImageFromSrc(iconUrl)
            .then((img) => state.patchImages.set(iconUrl, img))
            .catch(() => {})
        );
      }
    }
    if (tasks.length) {
      await Promise.all(tasks);
    }
  }

  const weightProbeCanvas = document.createElement("canvas");
  const weightProbeCtx = weightProbeCanvas.getContext("2d", { willReadFrequently: true });

  function measureFontSizeForCapHeight(fontStack, weight, capProbeText, targetCapH) {
    const probeSize = 100;
    ctx.font = `${weight} ${probeSize}px ${fontStack}`;
    const probe = ctx.measureText(capProbeText);
    const measuredH =
      (probe.actualBoundingBoxAscent || 0) + (probe.actualBoundingBoxDescent || 0);
    if (measuredH <= 10) return null;
    return (targetCapH / measuredH) * probeSize;
  }

  function measureTightTextSpan(context, text) {
    const m = context.measureText(text);
    if (
      typeof m.actualBoundingBoxLeft === "number" &&
      typeof m.actualBoundingBoxRight === "number"
    ) {
      // Spec: ink starts at x = -actualBoundingBoxLeft and ends at x = actualBoundingBoxRight
      const inkLeft = -m.actualBoundingBoxLeft;
      const inkWidth = m.actualBoundingBoxRight + m.actualBoundingBoxLeft;
      if (inkWidth > 0) {
        return { inkLeft, inkWidth, advanceWidth: m.width };
      }
    }
    return { inkLeft: 0, inkWidth: m.width, advanceWidth: m.width };
  }

  function measureRenderedInkDensity(fontStack, weight, fontSize, scaleX, text, boxW, capH) {
    if (!weightProbeCtx || capH < 10 || boxW < 8) return null;
    const probeH = Math.min(44, Math.max(18, Math.round(capH)));
    const s = probeH / capH;
    const probeW = Math.max(8, Math.min(420, Math.round(boxW * s)));
    weightProbeCanvas.width = probeW;
    weightProbeCanvas.height = probeH;

    weightProbeCtx.clearRect(0, 0, probeW, probeH);
    weightProbeCtx.save();
    weightProbeCtx.font = `${weight} ${fontSize * s}px ${fontStack}`;
    weightProbeCtx.fillStyle = "#000000";
    weightProbeCtx.textAlign = "left";
    weightProbeCtx.textBaseline = "alphabetic";
    const span = measureTightTextSpan(weightProbeCtx, text);
    weightProbeCtx.translate(-span.inkLeft * scaleX, probeH);
    if (Math.abs(scaleX - 1) > 0.005) {
      weightProbeCtx.scale(scaleX, 1);
    }
    weightProbeCtx.fillText(text, 0, 0);
    weightProbeCtx.restore();

    const data = weightProbeCtx.getImageData(0, 0, probeW, probeH).data;
    let ink = 0;
    const total = probeW * probeH;
    for (let i = 3; i < data.length; i += 4) {
      if (data[i] >= 128) ink++;
    }
    return total > 0 ? ink / total : null;
  }

  function calibrateFieldTypography(field) {
    // Auto-calibrate fontSize, fontWeight, and horizontal width directly against the real image's
    // cap/digit height and ink density so edited letters match the original size and boldness on any OS.
    if (!field.originalText || !field.box || field.box.height < 8) return;
    const s = field.style;
    const fontStack = FONT_STACKS[s.fontFamily] || s.fontStack || FONT_STACKS["sans-serif"];
    const cm = field.capMetrics;

    ctx.save();
    if (cm && cm.capHeight >= 8) {
      const capChars = field.originalText.replace(/[^A-Z0-9]/g, "");
      const capProbe = capChars.length >= 2 ? capChars : "H8";

      const fitForWeight = (weight) => {
        const exactSize = measureFontSizeForCapHeight(fontStack, weight, capProbe, cm.capHeight);
        if (!exactSize) return null;
        const clamped = Math.max(8, Math.min(240, exactSize));
        const rounded = Math.round(clamped * 2) / 2;
        ctx.font = `${weight} ${rounded}px ${fontStack}`;
        ctx.textAlign = "left";
        const span = measureTightTextSpan(ctx, field.originalText);
        const renderedW = span.inkWidth;
        const scaleX =
          field.originalText.length >= 2 && renderedW > 8 && field.box.width > 8
            ? Math.round(Math.max(0.84, Math.min(1.16, field.box.width / renderedW)) * 1000) / 1000
            : 1;
        return { weight, fontSize: rounded, scaleX };
      };

      let best = fitForWeight(s.fontWeight);

      // Calibrate fontWeight against the original cap-band ink density on the user's actual OS font
      if (cm.capHeight >= 14 && cm.inkDensity > 0.08 && field.originalText.length >= 2) {
        const candidates = [400, 500, 600, 700];
        let bestErr = Infinity;
        for (const w of candidates) {
          const fit = fitForWeight(w);
          if (!fit) continue;
          const density = measureRenderedInkDensity(
            fontStack,
            w,
            fit.fontSize,
            fit.scaleX,
            field.originalText,
            field.box.width,
            cm.capHeight
          );
          if (density === null) continue;
          // Mild tie-breaker toward server-estimated weight when two OS weights render identically
          const tieBreak = Math.abs(w - s.fontWeight) * 0.00008;
          const err = Math.abs(density - cm.inkDensity) + tieBreak;
          if (err < bestErr) {
            bestErr = err;
            best = fit;
          }
        }
      }

      if (best) {
        s.fontWeight = best.weight;
        s.fontSize = best.fontSize;
        s.scaleX = best.scaleX;
      }
    } else {
      const probeSize = 100;
      ctx.font = `${s.fontWeight} ${probeSize}px ${fontStack}`;
      const probe = ctx.measureText(field.originalText);
      const measuredH =
        (probe.actualBoundingBoxAscent || 0) + (probe.actualBoundingBoxDescent || 0);

      if (measuredH > 10) {
        const exactSize = (field.box.height / measuredH) * probeSize;
        const clamped = Math.max(
          8,
          Math.min(240, Math.max(s.fontSize * 0.68, Math.min(exactSize, s.fontSize * 1.35)))
        );
        const rounded = Math.round(clamped * 2) / 2;
        s.fontSize = rounded;

        ctx.font = `${s.fontWeight} ${rounded}px ${fontStack}`;
        ctx.textAlign = "left";
        const spanFinal = measureTightTextSpan(ctx, field.originalText);
        const renderedW = spanFinal.inkWidth;

        if (field.originalText.length >= 2 && renderedW > 8 && field.box.width > 8) {
          const rawScaleX = field.box.width / renderedW;
          s.scaleX = Math.round(Math.max(0.84, Math.min(1.16, rawScaleX)) * 1000) / 1000;
        } else {
          s.scaleX = 1;
        }
      }
    }
    ctx.restore();
    field.originalStyle = { ...s };
  }

  function normalizeFieldFromServer(raw) {
    const style = {
      fontFamily: raw.style?.fontFamily || "sans-serif",
      fontStack:
        FONT_STACKS[raw.style?.fontFamily || "sans-serif"] || FONT_STACKS["sans-serif"],
      fontSize: Number(raw.style?.fontSize) || 18,
      fontWeight: Number(raw.style?.fontWeight) || 400,
      color: raw.style?.color || "#111827",
      backgroundColor: raw.style?.backgroundColor || "#ffffff",
      backgroundUniform: Boolean(raw.style?.backgroundUniform),
      align: raw.style?.align || "left",
      scaleX: 1,
    };

    const field = {
      id: raw.id,
      text: raw.text,
      originalText: raw.originalText ?? raw.text,
      type: raw.type || classifyFieldType(raw.text),
      confidence: raw.confidence ?? 95,
      manual: false,
      box: { ...raw.box },
      fullBox: raw.fullBox ? { ...raw.fullBox } : { ...raw.box },
      capMetrics: raw.capMetrics ? { ...raw.capMetrics } : null,
      currencyIcon: raw.currencyIcon ? { ...raw.currencyIcon } : null,
      patchBox: raw.patchBox ? { ...raw.patchBox } : { ...raw.box },
      patchDataUrl: raw.patchDataUrl || null,
      offsetX: 0,
      offsetY: 0,
      bgMode: raw.patchDataUrl ? "inpaint" : "solid",
      style: { ...style },
      originalStyle: { ...style },
    };

    calibrateFieldTypography(field);
    return field;
  }

  function applyAnalysisResult(analysis, { preserveSamplePolicy = false } = {}) {
    state.width = analysis.width || state.imageEl.naturalWidth;
    state.height = analysis.height || state.imageEl.naturalHeight;
    state.cleanBaseDataUrl = analysis.cleanBaseDataUrl || null;
    state.serverFinancial = Boolean(analysis.financialDetection?.isFinancial);
    state.serverRequiresWatermark = preserveSamplePolicy
      ? Boolean(analysis.financialDetection?.isFinancial)
      : Boolean(
          analysis.financialDetection?.requiresSampleWatermark ??
            analysis.financialDetection?.isFinancial ??
            true
        );
    state.financialReasons = analysis.financialDetection?.reasons || [];

    const normalized = (analysis.fields || []).map(normalizeFieldFromServer);
    state.fields = normalized;
    state.initialFields = cloneFieldsForHistory(normalized);
    state.selectedFieldId = normalized.length ? normalized[0].id : null;
    state.history = [cloneFieldsForHistory(normalized)];
    state.historyIndex = 0;

    return preloadPatches(state.fields).then(() => {
      renderAll();
    });
  }

  async function loadUploadedFile(file) {
    hideAlert();
    const validTypes = ["image/png", "image/jpeg", "image/webp"];
    const validExt = /\.(png|jpe?g|webp)$/i.test(file.name || "");
    if (!validTypes.includes(file.type) && !validExt) {
      showAlert("Unsupported file format. Please upload a PNG, JPG, JPEG, or WebP image.");
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      showAlert("Image is larger than 15 MB. Please choose a smaller file.");
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    try {
      const img = await loadImageFromSrc(objectUrl);
      state.file = file;
      state.fileName = file.name || "uploaded-image.png";
      state.imageEl = img;
      state.width = img.naturalWidth;
      state.height = img.naturalHeight;
      state.fields = [];
      state.initialFields = [];
      state.selectedFieldId = null;
      state.isUserUpload = true;
      state.serverRequiresWatermark = true;
      state.serverFinancial = false;
      state.financialReasons = [];
      state.cleanBaseDataUrl = null;
      state.compareOriginal = false;
      state.drawMode = false;

      showCanvasWorkspace();
      computeFitZoom();
      renderCanvas();
      updateToolbarState();
      renderFieldsList();
      renderInspector();

      await runOcrOnCurrentFile();
    } catch (err) {
      showAlert(err.message || "Failed to load the selected image.");
    } finally {
      URL.revokeObjectURL(objectUrl);
    }
  }

  async function runOcrOnCurrentFile({ preserveSamplePolicy = false } = {}) {
    if (!state.file) return;

    if (!state.backendAvailable) {
      showAlert(
        "Local Python/Tesseract server is not connected in static preview mode. Use '+ Region' to select any text area on your image, or run `python app.py` locally for automatic Tesseract + OpenCV OCR.",
        "info"
      );
      return;
    }

    setScanning(true, "Scanning image with local Tesseract + OpenCV…");
    try {
      const formData = new FormData();
      formData.append("image", state.file, state.fileName);

      const resp = await fetch("/api/analyze", {
        method: "POST",
        body: formData,
      });

      let payload;
      try {
        payload = await resp.json();
      } catch {
        throw new Error(`Server returned an unreadable response (HTTP ${resp.status}).`);
      }

      if (!resp.ok) {
        throw new Error(payload.error || `OCR scan failed (HTTP ${resp.status}).`);
      }

      await applyAnalysisResult(payload, { preserveSamplePolicy });
      if (state.fields.length === 0) {
        showAlert(
          "No readable text was detected automatically. You can click '+ Region' to draw an editable text box anywhere on the image.",
          "info"
        );
      }
    } catch (err) {
      showAlert(
        err.message ||
          "Could not reach the local OCR service. Make sure Flask (`python app.py`) is running."
      );
    } finally {
      setScanning(false);
    }
  }

  async function loadSampleDesign(sampleKey) {
    hideAlert();
    const fallback = window.SAMPLE_FALLBACK_DATA?.[sampleKey];
    if (!fallback) {
      showAlert("Sample design not found.");
      return;
    }

    try {
      const resp = await fetch(fallback.src);
      if (!resp.ok) throw new Error("Failed to fetch sample image.");
      const blob = await resp.blob();
      const file = new File([blob], fallback.filename, { type: "image/png" });
      const img = await loadImageFromSrc(fallback.src);

      state.file = file;
      state.fileName = fallback.filename;
      state.imageEl = img;
      state.width = img.naturalWidth;
      state.height = img.naturalHeight;
      state.isUserUpload = sampleKey === "payment-sample";
      state.serverRequiresWatermark = sampleKey === "payment-sample";
      state.compareOriginal = false;
      state.drawMode = false;

      showCanvasWorkspace();
      computeFitZoom();
      renderCanvas();

      if (state.backendAvailable) {
        await runOcrOnCurrentFile({ preserveSamplePolicy: true });
      } else {
        await applyAnalysisResult(fallback.analysis, { preserveSamplePolicy: true });
      }
    } catch (err) {
      showAlert(err.message || "Failed to load sample design.");
    }
  }

  function setScanning(active, titleText) {
    state.isScanning = active;
    if (titleText) el.scanTitle.textContent = titleText;
    el.scanOverlay.classList.toggle("hidden", !active);
    updateToolbarState();
  }

  function showCanvasWorkspace() {
    el.emptyState.classList.add("hidden");
    el.stageBar.classList.remove("hidden");
    el.canvasViewport.classList.remove("hidden");
    el.canvas.width = state.width;
    el.canvas.height = state.height;
  }

  // ---------- Zoom & Coordinate Mapping ----------

  function computeFitZoom() {
    if (!state.width || !state.height) return;
    const padX = 56;
    const padY = 56;
    const availW = Math.max(240, el.canvasViewport.clientWidth - padX);
    const availH = Math.max(240, el.canvasViewport.clientHeight - padY);
    const ratio = Math.min(availW / state.width, availH / state.height, 1);
    state.fitZoom = Math.max(0.2, Math.round(ratio * 100) / 100);
    setZoom(state.fitZoom);
  }

  function setZoom(nextZoom) {
    state.zoom = Math.max(0.2, Math.min(3.0, Math.round(nextZoom * 100) / 100));
    const displayW = Math.round(state.width * state.zoom);
    const displayH = Math.round(state.height * state.zoom);
    el.canvas.style.width = `${displayW}px`;
    el.canvas.style.height = `${displayH}px`;
    el.zoomLabel.textContent = `${Math.round(state.zoom * 100)}%`;
  }

  function canvasCoordsFromEvent(evt) {
    const rect = el.canvas.getBoundingClientRect();
    const scaleX = state.width / rect.width;
    const scaleY = state.height / rect.height;
    return {
      x: (evt.clientX - rect.left) * scaleX,
      y: (evt.clientY - rect.top) * scaleY,
    };
  }

  // ---------- Canvas Compositing & Watermark Rendering ----------

  function drawFieldText(targetCtx, field) {
    const s = field.style;
    const fontStack = FONT_STACKS[s.fontFamily] || s.fontStack || FONT_STACKS["sans-serif"];
    const scaleX = s.scaleX || 1;
    const box = field.box;
    const fullBox = field.fullBox || box;

    targetCtx.save();
    targetCtx.font = `${s.fontWeight} ${s.fontSize}px ${fontStack}`;
    targetCtx.fillStyle = s.color;
    targetCtx.textBaseline = "alphabetic";

    const icon = field.currencyIcon;
    const iconImg = icon?.dataUrl ? state.patchImages.get(icon.dataUrl) : null;
    const renderText =
      icon && iconImg && /^[₹$€£¥*]\s*/.test(field.text)
        ? field.text.replace(/^[₹$€£¥*]\s*/, "")
        : field.text;

    let drawY;
    if (field.capMetrics && field.capMetrics.baselineOffset > 0) {
      const sizeDelta = s.fontSize - (field.originalStyle?.fontSize || s.fontSize);
      drawY = box.y + field.capMetrics.baselineOffset + sizeDelta * 0.36 + field.offsetY;
    } else {
      const baselineRef = field.originalText || renderText || "Mg";
      const baseMetrics = targetCtx.measureText(baselineRef);
      const ascent = baseMetrics.actualBoundingBoxAscent || s.fontSize * 0.72;
      const descent = baseMetrics.actualBoundingBoxDescent || s.fontSize * 0.12;
      const glyphHeight = ascent + descent;
      drawY = box.y + (box.height - glyphHeight) / 2 + ascent + field.offsetY;
    }

    const metrics = targetCtx.measureText(renderText || "Mg");

    if (icon && iconImg) {
      targetCtx.textAlign = "left";
      const span = measureTightTextSpan(targetCtx, renderText || "0");
      const scaledTextW = span.inkWidth * scaleX;
      const totalW = icon.width + icon.gap + scaledTextW;
      let groupLeft = fullBox.x + field.offsetX;
      if (s.align === "center") {
        groupLeft = fullBox.x + (fullBox.width - totalW) / 2 + field.offsetX;
      } else if (s.align === "right") {
        groupLeft = fullBox.x + fullBox.width - totalW + field.offsetX;
      }

      const iconY = box.y + (icon.offsetY || 0) + field.offsetY;
      targetCtx.drawImage(iconImg, groupLeft, iconY, icon.width, icon.height);

      // Compensate for the font's left side-bearing so the visual gap from currency icon to first digit is exact
      const textLeft = groupLeft + icon.width + icon.gap - span.inkLeft * scaleX;
      targetCtx.translate(textLeft, drawY);
      if (Math.abs(scaleX - 1) > 0.005) {
        targetCtx.scale(scaleX, 1);
      }
      targetCtx.fillText(renderText, 0, 0);
      targetCtx.restore();
      return;
    }

    targetCtx.textAlign = s.align || "left";
    let drawX = box.x + field.offsetX;
    if (s.align === "center") {
      drawX = box.x + box.width / 2 + field.offsetX;
    } else if (s.align === "right") {
      drawX = box.x + box.width + field.offsetX;
    }

    targetCtx.translate(drawX, drawY);
    if (Math.abs(scaleX - 1) > 0.005) {
      targetCtx.scale(scaleX, 1);
    }
    targetCtx.fillText(renderText, 0, 0);
    targetCtx.restore();
  }

  function drawFinancialWatermark(targetCtx, w, h) {
    targetCtx.save();

    // 1. Repeating subtle diagonal watermark across the full image
    const diagFontSize = Math.max(18, Math.round(Math.min(w, h) * 0.032));
    targetCtx.font = `700 ${diagFontSize}px ${FONT_STACKS["sans-serif"]}`;
    targetCtx.fillStyle = "rgba(185, 28, 28, 0.14)";
    targetCtx.textAlign = "center";
    targetCtx.textBaseline = "middle";

    targetCtx.save();
    targetCtx.translate(w / 2, h / 2);
    targetCtx.rotate((-24 * Math.PI) / 180);
    const stepX = Math.max(360, diagFontSize * 18);
    const stepY = Math.max(130, diagFontSize * 5.2);
    const span = Math.hypot(w, h);
    for (let y = -span; y <= span; y += stepY) {
      for (let x = -span; x <= span; x += stepX) {
        targetCtx.fillText(REQUIRED_WATERMARK_TEXT, x, y);
      }
    }
    targetCtx.restore();

    // 2. High-contrast top and bottom compliance ribbons
    const barH = Math.max(28, Math.round(Math.min(w, h) * 0.042));
    const barFontSize = Math.max(12, Math.round(barH * 0.46));

    const drawRibbon = (yPos) => {
      targetCtx.fillStyle = "rgba(153, 27, 27, 0.92)";
      targetCtx.fillRect(0, yPos, w, barH);
      targetCtx.fillStyle = "#fef3c7";
      targetCtx.font = `700 ${barFontSize}px ${FONT_STACKS["sans-serif"]}`;
      targetCtx.textAlign = "center";
      targetCtx.textBaseline = "middle";
      targetCtx.fillText(REQUIRED_WATERMARK_TEXT, w / 2, yPos + barH / 2 + 0.5);
    };

    drawRibbon(0);
    drawRibbon(h - barH);
    targetCtx.restore();
  }

  function renderDesignToContext(targetCtx, { includeGuides = false, showOriginal = false } = {}) {
    if (!state.imageEl) return;
    const w = state.width;
    const h = state.height;

    targetCtx.clearRect(0, 0, w, h);
    targetCtx.drawImage(state.imageEl, 0, 0, w, h);

    if (!showOriginal) {
      const modifiedFields = state.fields.filter(isFieldModified);

      // Pass 1: Paint clean background patches for all modified fields first (zero duplicate text)
      for (const field of modifiedFields) {
        const pb = field.patchBox || field.box;
        if (field.bgMode === "inpaint" && field.patchDataUrl) {
          const patchImg = state.patchImages.get(field.patchDataUrl);
          if (patchImg) {
            targetCtx.drawImage(patchImg, pb.x, pb.y, pb.width, pb.height);
            continue;
          }
        }
        targetCtx.save();
        targetCtx.fillStyle = field.style.backgroundColor || "#ffffff";
        targetCtx.fillRect(pb.x, pb.y, pb.width, pb.height);
        targetCtx.restore();
      }

      // Pass 2: Draw updated text cleanly on top of reconstructed backgrounds
      for (const field of modifiedFields) {
        drawFieldText(targetCtx, field);
      }
    }

    // Mandatory compliance watermark for payment confirmation / financial designs
    const fin = evaluateFinancialProtection();
    if (fin.isFinancial) {
      drawFinancialWatermark(targetCtx, w, h);
    }

    // Subtle interactive guides (preview only, NEVER included in exports)
    if (includeGuides && !showOriginal) {
      for (const field of state.fields) {
        const isSelected = field.id === state.selectedFieldId;
        const isHovered = field.id === state.hoveredFieldId;
        const modified = isFieldModified(field);

        if (!state.showGuides && !isSelected && !isHovered) continue;

        const pad = 3;
        const guideBox = field.fullBox || field.box;
        const rx = guideBox.x + field.offsetX - pad;
        const ry = guideBox.y + field.offsetY - pad;
        const rw = guideBox.width + pad * 2;
        const rh = guideBox.height + pad * 2;

        targetCtx.save();
        if (isSelected) {
          targetCtx.strokeStyle = "#3b82f6";
          targetCtx.lineWidth = Math.max(1.8, 2 / state.zoom);
          targetCtx.strokeRect(rx, ry, rw, rh);
        } else if (isHovered) {
          targetCtx.strokeStyle = "#60a5fa";
          targetCtx.lineWidth = Math.max(1.4, 1.5 / state.zoom);
          targetCtx.strokeRect(rx, ry, rw, rh);
        } else if (modified) {
          targetCtx.strokeStyle = "rgba(16, 185, 129, 0.72)";
          targetCtx.lineWidth = Math.max(1, 1.2 / state.zoom);
          targetCtx.setLineDash([4, 3]);
          targetCtx.strokeRect(rx, ry, rw, rh);
        } else {
          targetCtx.strokeStyle = "rgba(59, 130, 246, 0.32)";
          targetCtx.lineWidth = Math.max(1, 1 / state.zoom);
          targetCtx.setLineDash([3, 3]);
          targetCtx.strokeRect(rx, ry, rw, rh);
        }
        targetCtx.restore();
      }
    }

    // Manual region drag preview box
    if (includeGuides && state.drawMode && state.drawStart && state.drawCurrent) {
      const x = Math.min(state.drawStart.x, state.drawCurrent.x);
      const y = Math.min(state.drawStart.y, state.drawCurrent.y);
      const rw = Math.abs(state.drawCurrent.x - state.drawStart.x);
      const rh = Math.abs(state.drawCurrent.y - state.drawStart.y);
      targetCtx.save();
      targetCtx.strokeStyle = "#f59e0b";
      targetCtx.fillStyle = "rgba(245, 158, 11, 0.16)";
      targetCtx.lineWidth = Math.max(1.5, 2 / state.zoom);
      targetCtx.setLineDash([5, 4]);
      targetCtx.fillRect(x, y, rw, rh);
      targetCtx.strokeRect(x, y, rw, rh);
      targetCtx.restore();
    }
  }

  function renderCanvas() {
    if (!state.imageEl) return;
    renderDesignToContext(ctx, {
      includeGuides: true,
      showOriginal: state.compareOriginal,
    });
  }

  // ---------- UI Rendering (Sidebar, Inspector, Toolbar) ----------

  function updateToolbarState() {
    const hasImg = Boolean(state.imageEl);
    const modifiedCount = state.fields.filter(isFieldModified).length;
    const fin = evaluateFinancialProtection();

    el.undoBtn.disabled = !hasImg || state.historyIndex <= 0;
    el.redoBtn.disabled = !hasImg || state.historyIndex >= state.history.length - 1;
    el.resetAllBtn.disabled = !hasImg || modifiedCount === 0;
    el.toggleGuidesBtn.disabled = !hasImg;
    el.toggleGuidesBtn.classList.toggle("active", state.showGuides);
    el.compareBtn.disabled = !hasImg;
    el.compareBtn.classList.toggle("active", state.compareOriginal);
    el.compareBadge.classList.toggle("hidden", !state.compareOriginal);
    el.addRegionBtn.disabled = !hasImg || state.isScanning;
    el.addRegionBtn.classList.toggle("active", state.drawMode);
    el.drawModeHint.classList.toggle("hidden", !state.drawMode);
    el.canvas.classList.toggle("draw-mode", state.drawMode);

    el.exportPngBtn.disabled = !hasImg || state.isScanning;
    el.exportJpgBtn.disabled = !hasImg || state.isScanning;
    el.exportHtmlBtn.disabled = !hasImg || state.isScanning;

    const canSave = hasImg && !state.isScanning && modifiedCount > 0;
    if (el.saveChangesBtn) {
      el.saveChangesBtn.classList.toggle("hidden", !canSave);
      el.saveChangesBtn.disabled = !canSave;
    }
    if (el.saveChangesLabel) {
      el.saveChangesLabel.textContent = modifiedCount > 0 ? `Save (${modifiedCount})` : "Save";
    }
    if (el.saveChangesBar) {
      el.saveChangesBar.classList.toggle("hidden", !canSave);
    }
    if (el.saveChangesCount) {
      el.saveChangesCount.textContent =
        modifiedCount === 1 ? "1 edit ready to save" : `${modifiedCount} edits ready to save`;
    }
    el.fieldSearchInput.disabled = !hasImg;
    el.rescanBtn.disabled = !hasImg || state.isScanning || !state.backendAvailable;

    if (hasImg) {
      el.fileNameLabel.textContent = state.fileName;
      el.dimensionsLabel.textContent = `${state.width} × ${state.height} px`;
      el.fieldStatsLabel.textContent =
        modifiedCount > 0
          ? `${state.fields.length} fields · ${modifiedCount} edited`
          : `${state.fields.length} fields detected`;
    }

    el.fieldsCountBadge.textContent = String(state.fields.length);
    el.financialBadge.classList.toggle("hidden", !fin.isFinancial);
    el.financialNotice.classList.toggle("hidden", !fin.isFinancial);
    if (fin.isFinancial && fin.reasons.length) {
      el.financialReason.textContent = `${fin.reasons[0]}. All previews and PNG, JPG, and HTML exports remain visibly marked "${REQUIRED_WATERMARK_TEXT}".`;
    }
  }

  function getFilteredFields() {
    const q = state.searchQuery.trim().toLowerCase();
    return state.fields.filter((f) => {
      if (state.filterType === "datetime") {
        if (f.type !== "date" && f.type !== "time") return false;
      } else if (state.filterType !== "all" && f.type !== state.filterType) {
        return false;
      }
      if (q) {
        const hay = `${f.text} ${f.originalText} ${f.type}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function renderFieldsList() {
    el.fieldsList.textContent = "";

    if (!state.imageEl) {
      const empty = document.createElement("div");
      empty.className = "fields-empty";
      empty.textContent =
        "Upload an image or open a sample design to automatically detect editable text and numbers.";
      el.fieldsList.appendChild(empty);
      return;
    }

    const filtered = getFilteredFields();
    if (!filtered.length) {
      const empty = document.createElement("div");
      empty.className = "fields-empty";
      empty.textContent = state.fields.length
        ? "No detected fields match your current filter."
        : "No fields detected yet. Click '+ Region' in the toolbar to select a text area manually.";
      el.fieldsList.appendChild(empty);
      return;
    }

    for (const field of filtered) {
      const modified = isFieldModified(field);
      const item = document.createElement("div");
      item.className = "field-item";
      item.dataset.fieldId = field.id;
      if (field.id === state.selectedFieldId) item.classList.add("selected");
      if (modified) item.classList.add("modified");

      const top = document.createElement("div");
      top.className = "field-item-top";

      const badges = document.createElement("div");
      badges.className = "field-badges";

      const typeBadge = document.createElement("span");
      typeBadge.className = `type-badge type-${field.type}`;
      typeBadge.textContent = field.type;
      badges.appendChild(typeBadge);

      const swatch = document.createElement("span");
      swatch.className = "swatch-dot";
      swatch.style.backgroundColor = field.style.color;
      swatch.title = `Text color ${field.style.color}`;
      badges.appendChild(swatch);

      const sizeTag = document.createElement("span");
      sizeTag.className = "field-size-tag";
      sizeTag.textContent = `${field.style.fontSize}px`;
      badges.appendChild(sizeTag);

      top.appendChild(badges);

      if (modified) {
        const resetBtn = document.createElement("button");
        resetBtn.type = "button";
        resetBtn.className = "field-mini-reset";
        resetBtn.textContent = "Reset";
        resetBtn.addEventListener("click", (evt) => {
          evt.stopPropagation();
          resetSingleField(field.id);
        });
        top.appendChild(resetBtn);
      }

      const input = document.createElement("input");
      input.type = "text";
      input.className = "field-inline-input";
      input.value = field.text;
      input.setAttribute("aria-label", `Edit ${field.type} field`);
      input.addEventListener("focus", () => {
        if (state.selectedFieldId !== field.id) {
          selectField(field.id, false);
        }
      });
      input.addEventListener("input", (evt) => {
        updateFieldText(field.id, evt.target.value, false);
      });

      item.addEventListener("click", () => {
        selectField(field.id, false);
      });
      item.addEventListener("mouseenter", () => {
        state.hoveredFieldId = field.id;
        renderCanvas();
      });
      item.addEventListener("mouseleave", () => {
        if (state.hoveredFieldId === field.id) {
          state.hoveredFieldId = null;
          renderCanvas();
        }
      });

      item.appendChild(top);
      if (field.currencyIcon) {
        const wrap = document.createElement("div");
        wrap.className = "field-input-wrap";
        const chip = document.createElement("span");
        chip.className = "currency-prefix-chip";
        chip.title = "Original currency icon is preserved automatically";
        if (field.currencyIcon.symbol) {
          chip.textContent = field.currencyIcon.symbol;
        } else if (field.currencyIcon.dataUrl) {
          const iconPreview = document.createElement("img");
          iconPreview.src = field.currencyIcon.dataUrl;
          iconPreview.alt = "Currency icon";
          chip.appendChild(iconPreview);
        }
        wrap.appendChild(chip);
        wrap.appendChild(input);
        item.appendChild(wrap);
      } else {
        item.appendChild(input);
      }
      el.fieldsList.appendChild(item);
    }
  }

  function renderInspector() {
    const field = state.fields.find((f) => f.id === state.selectedFieldId);
    if (!field) {
      el.inspectorPanel.classList.add("hidden");
      return;
    }

    el.inspectorPanel.classList.remove("hidden");
    el.inspectorMeta.textContent = `${field.type.toUpperCase()} · (${field.box.x}, ${field.box.y}) ${field.box.width}×${field.box.height}`;

    if (document.activeElement !== el.propText) {
      el.propText.value = field.text;
    }
    el.propFontFamily.value = field.style.fontFamily;
    el.propFontWeight.value = String(field.style.fontWeight);
    el.propFontSize.value = String(field.style.fontSize);
    el.propColor.value = field.style.color;
    el.propColorHex.value = field.style.color;
    el.propBgMode.value = field.bgMode;
    el.propOffsetX.value = String(field.offsetX);
    el.propOffsetY.value = String(field.offsetY);
    el.propBgColor.value = field.style.backgroundColor;
    el.propBgColorHex.value = field.style.backgroundColor;
    el.solidBgRow.classList.toggle("hidden", field.bgMode !== "solid");

    el.propAlignGroup.querySelectorAll("button").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.align === field.style.align);
    });
  }

  function renderAll() {
    updateToolbarState();
    renderCanvas();
    renderFieldsList();
    renderInspector();
  }

  // ---------- Field Mutation Helpers ----------

  function selectField(fieldId, scrollSidebar = true) {
    state.selectedFieldId = fieldId;
    renderCanvas();
    renderInspector();
    // Update selected class cleanly without tearing down active inputs
    el.fieldsList.querySelectorAll(".field-item").forEach((node) => {
      node.classList.toggle("selected", node.dataset.fieldId === fieldId);
      if (scrollSidebar && node.dataset.fieldId === fieldId) {
        node.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
    });
  }

  function updateFieldText(fieldId, newText, syncSidebarInput = true) {
    const field = state.fields.find((f) => f.id === fieldId);
    if (!field) return;
    field.text = newText;
    field.type = field.currencyIcon ? "amount" : classifyFieldType(newText || field.originalText);

    if (syncSidebarInput) {
      const node = el.fieldsList.querySelector(
        `.field-item[data-field-id="${CSS.escape(fieldId)}"] .field-inline-input`
      );
      if (node && document.activeElement !== node) {
        node.value = newText;
      }
    }
    if (state.selectedFieldId === fieldId && document.activeElement !== el.propText) {
      el.propText.value = newText;
    }

    const itemNode = el.fieldsList.querySelector(
      `.field-item[data-field-id="${CSS.escape(fieldId)}"]`
    );
    if (itemNode) {
      itemNode.classList.toggle("modified", isFieldModified(field));
    }

    pushHistory(false);
    updateToolbarState();
    renderCanvas();
  }

  function updateSelectedFieldStyle(patch, immediateHistory = true) {
    const field = state.fields.find((f) => f.id === state.selectedFieldId);
    if (!field) return;

    if (patch.fontFamily !== undefined) {
      field.style.fontFamily = patch.fontFamily;
      field.style.fontStack = FONT_STACKS[patch.fontFamily] || FONT_STACKS["sans-serif"];
    }
    if (patch.fontWeight !== undefined) field.style.fontWeight = Number(patch.fontWeight);
    if (patch.fontSize !== undefined) {
      field.style.fontSize = Math.max(8, Math.min(240, Number(patch.fontSize) || 16));
    }
    if (patch.color !== undefined) field.style.color = patch.color;
    if (patch.align !== undefined) field.style.align = patch.align;
    if (patch.backgroundColor !== undefined) field.style.backgroundColor = patch.backgroundColor;
    if (patch.bgMode !== undefined) field.bgMode = patch.bgMode;
    if (patch.offsetX !== undefined) field.offsetX = Number(patch.offsetX) || 0;
    if (patch.offsetY !== undefined) field.offsetY = Number(patch.offsetY) || 0;

    pushHistory(immediateHistory);
    renderAll();
  }

  function resetSingleField(fieldId) {
    const idx = state.fields.findIndex((f) => f.id === fieldId);
    if (idx === -1) return;
    const field = state.fields[idx];
    if (field.manual) {
      state.fields.splice(idx, 1);
      if (state.selectedFieldId === fieldId) state.selectedFieldId = null;
    } else {
      field.text = field.originalText;
      field.type = field.currencyIcon ? "amount" : classifyFieldType(field.originalText);
      field.style = { ...field.originalStyle };
      field.offsetX = 0;
      field.offsetY = 0;
      field.bgMode = field.patchDataUrl ? "inpaint" : "solid";
    }
    pushHistory(true);
    renderAll();
  }

  // ---------- Inline Direct-on-Canvas Editing ----------

  function openInlineCanvasEditor(field) {
    const scale = state.zoom;
    const input = el.inlineCanvasInput;
    input.value = field.text;
    input.style.left = `${Math.max(4, (field.box.x + field.offsetX - 6) * scale)}px`;
    input.style.top = `${Math.max(4, (field.box.y + field.offsetY - 6) * scale)}px`;
    input.style.minWidth = `${Math.max(120, (field.box.width + 24) * scale)}px`;
    input.style.fontSize = `${Math.max(13, Math.round(field.style.fontSize * scale * 0.9))}px`;
    input.dataset.fieldId = field.id;
    input.classList.remove("hidden");
    input.focus();
    input.select();
  }

  function closeInlineCanvasEditor(commit = true) {
    const input = el.inlineCanvasInput;
    if (input.classList.contains("hidden")) return;
    const fieldId = input.dataset.fieldId;
    if (commit && fieldId) {
      updateFieldText(fieldId, input.value, true);
      pushHistory(true);
      renderFieldsList();
    }
    input.classList.add("hidden");
    input.dataset.fieldId = "";
  }

  // ---------- Manual Region Creation ----------

  function sampleClientRegionAppearance(x, y, w, h) {
    const temp = document.createElement("canvas");
    temp.width = state.width;
    temp.height = state.height;
    const tctx = temp.getContext("2d");
    tctx.drawImage(state.imageEl, 0, 0);

    const pad = 4;
    const sx = Math.max(0, Math.floor(x - pad));
    const sy = Math.max(0, Math.floor(y - pad));
    const sw = Math.min(state.width - sx, Math.ceil(w + pad * 2));
    const sh = Math.min(state.height - sy, Math.ceil(h + pad * 2));
    const data = tctx.getImageData(sx, sy, sw, sh).data;

    let rSum = 0;
    let gSum = 0;
    let bSum = 0;
    let count = 0;
    for (let py = 0; py < sh; py++) {
      for (let px = 0; px < sw; px++) {
        if (py === 0 || py === sh - 1 || px === 0 || px === sw - 1) {
          const i = (py * sw + px) * 4;
          rSum += data[i];
          gSum += data[i + 1];
          bSum += data[i + 2];
          count++;
        }
      }
    }
    const bgR = count ? Math.round(rSum / count) : 255;
    const bgG = count ? Math.round(gSum / count) : 255;
    const bgB = count ? Math.round(bSum / count) : 255;
    const toHex = (r, g, b) =>
      "#" + [r, g, b].map((c) => c.toString(16).padStart(2, "0")).join("");

    const lum = 0.299 * bgR + 0.587 * bgG + 0.114 * bgB;
    const textColor = lum < 128 ? "#ffffff" : "#0f172a";

    return {
      backgroundColor: toHex(bgR, bgG, bgB),
      color: textColor,
      fontSize: Math.max(12, Math.round(h * 0.85)),
    };
  }

  async function createManualRegion(x, y, w, h) {
    const rx = Math.max(0, Math.round(x));
    const ry = Math.max(0, Math.round(y));
    const rw = Math.max(16, Math.round(w));
    const rh = Math.max(12, Math.round(h));

    const sampled = sampleClientRegionAppearance(rx, ry, rw, rh);
    let patchBox = {
      x: Math.max(0, rx - 4),
      y: Math.max(0, ry - 4),
      width: Math.min(state.width - Math.max(0, rx - 4), rw + 8),
      height: Math.min(state.height - Math.max(0, ry - 4), rh + 8),
    };
    let patchDataUrl = null;
    let bgColor = sampled.backgroundColor;

    if (state.backendAvailable && state.file) {
      try {
        const fd = new FormData();
        fd.append("image", state.file, state.fileName);
        fd.append("x", String(rx));
        fd.append("y", String(ry));
        fd.append("width", String(rw));
        fd.append("height", String(rh));
        const resp = await fetch("/api/inpaint-region", { method: "POST", body: fd });
        if (resp.ok) {
          const data = await resp.json();
          patchBox = data.patchBox || patchBox;
          patchDataUrl = data.patchDataUrl || null;
          bgColor = data.backgroundColor || bgColor;
        }
      } catch {
        // Fallback smoothly to sampled solid color
      }
    }

    const id = `manual-${Date.now()}`;
    const style = {
      fontFamily: "sans-serif",
      fontStack: FONT_STACKS["sans-serif"],
      fontSize: sampled.fontSize,
      fontWeight: 600,
      color: sampled.color,
      backgroundColor: bgColor,
      backgroundUniform: true,
      align: "left",
      scaleX: 1,
    };

    const field = {
      id,
      text: "New text",
      originalText: "",
      type: "text",
      confidence: 100,
      manual: true,
      box: { x: rx, y: ry, width: rw, height: rh },
      fullBox: { x: rx, y: ry, width: rw, height: rh },
      capMetrics: null,
      currencyIcon: null,
      patchBox,
      patchDataUrl,
      offsetX: 0,
      offsetY: 0,
      bgMode: patchDataUrl ? "inpaint" : "solid",
      style: { ...style },
      originalStyle: { ...style },
    };

    state.fields.push(field);
    state.selectedFieldId = id;
    state.drawMode = false;
    await preloadPatches([field]);
    pushHistory(true);
    renderAll();
    openInlineCanvasEditor(field);
  }

  // ---------- Exports (PNG, JPG, Editable HTML) ----------

  function triggerDownload(blobOrDataUrl, filename) {
    const a = document.createElement("a");
    if (typeof blobOrDataUrl === "string") {
      a.href = blobOrDataUrl;
    } else {
      a.href = URL.createObjectURL(blobOrDataUrl);
    }
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    if (typeof blobOrDataUrl !== "string") {
      setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    }
  }

  function exportRaster(format) {
    if (!state.imageEl) return;
    closeInlineCanvasEditor(true);

    const outCanvas = document.createElement("canvas");
    outCanvas.width = state.width;
    outCanvas.height = state.height;
    const outCtx = outCanvas.getContext("2d");

    if (format === "jpg") {
      outCtx.fillStyle = "#ffffff";
      outCtx.fillRect(0, 0, state.width, state.height);
    }
    renderDesignToContext(outCtx, { includeGuides: false, showOriginal: false });

    const mime = format === "jpg" ? "image/jpeg" : "image/png";
    const quality = format === "jpg" ? 0.95 : undefined;
    const base = sanitizeFilenameBase(state.fileName);
    const ext = format === "jpg" ? "jpg" : "png";

    outCanvas.toBlob(
      (blob) => {
        if (!blob) {
          showAlert("Failed to generate exported image.");
          return;
        }
        triggerDownload(blob, `${base}-edited.${ext}`);
      },
      mime,
      quality
    );
  }

  async function buildCleanBaseForHtmlExport() {
    const outCanvas = document.createElement("canvas");
    outCanvas.width = state.width;
    outCanvas.height = state.height;
    const outCtx = outCanvas.getContext("2d");

    // Prefer the server's full-image OpenCV inpainted clean background (zero duplicate text)
    if (state.cleanBaseDataUrl) {
      try {
        const cleanImg = await loadImageFromSrc(state.cleanBaseDataUrl);
        outCtx.drawImage(cleanImg, 0, 0, state.width, state.height);
      } catch {
        outCtx.drawImage(state.imageEl, 0, 0, state.width, state.height);
      }
    } else {
      outCtx.drawImage(state.imageEl, 0, 0, state.width, state.height);
    }

    // Also erase any manually added regions on the clean base
    for (const field of state.fields) {
      if (field.manual || !state.cleanBaseDataUrl) {
        const pb = field.patchBox || field.box;
        const patchImg = field.patchDataUrl ? state.patchImages.get(field.patchDataUrl) : null;
        if (field.bgMode === "inpaint" && patchImg) {
          outCtx.drawImage(patchImg, pb.x, pb.y, pb.width, pb.height);
        } else {
          outCtx.fillStyle = field.style.backgroundColor || "#ffffff";
          outCtx.fillRect(pb.x, pb.y, pb.width, pb.height);
        }
      }
    }

    // Bake compliance watermark directly into the exported base pixels if financial
    const fin = evaluateFinancialProtection();
    if (fin.isFinancial) {
      drawFinancialWatermark(outCtx, state.width, state.height);
    }

    return outCanvas.toDataURL("image/png");
  }

  async function exportEditableHtml() {
    if (!state.imageEl) return;
    closeInlineCanvasEditor(true);

    const baseImageDataUrl = await buildCleanBaseForHtmlExport();
    const fin = evaluateFinancialProtection();
    const baseName = sanitizeFilenameBase(state.fileName);

    const layersHtml = state.fields
      .map((f) => {
        const s = f.style;
        const fontStack = (
          FONT_STACKS[s.fontFamily] ||
          FONT_STACKS["sans-serif"]
        ).replace(/"/g, "'");
        const safeColor = /^#[0-9a-fA-F]{6}$/.test(s.color || "") ? s.color : "#0f172a";
        const safeAlign = ["left", "center", "right"].includes(s.align) ? s.align : "left";
        const safeSize = Math.max(8, Math.min(240, Number(s.fontSize) || 16));
        const safeWeight = [400, 500, 600, 700].includes(Number(s.fontWeight))
          ? Number(s.fontWeight)
          : 400;
        const layoutBox = f.fullBox || f.box;
        const left = Math.round(layoutBox.x + f.offsetX);
        const top = Math.round(layoutBox.y + f.offsetY);
        const minW = Math.max(Math.round(layoutBox.width), 20);
        const minH = Math.max(Math.round(layoutBox.height), 14);
        const justify =
          safeAlign === "center" ? "center" : safeAlign === "right" ? "flex-end" : "flex-start";

        const styleAttr = [
          `left:${left}px`,
          `top:${top}px`,
          `min-width:${minW}px`,
          `min-height:${minH}px`,
          `font-family:${fontStack}`,
          `font-size:${safeSize}px`,
          `font-weight:${safeWeight}`,
          `color:${safeColor}`,
          `text-align:${safeAlign}`,
          `justify-content:${justify}`,
        ].join(";");

        if (f.currencyIcon?.dataUrl) {
          const ic = f.currencyIcon;
          const gapPx = Math.max(1, Math.round(ic.gap || 2));
          const icW = Math.max(4, Math.round(ic.width || 14));
          const icH = Math.max(4, Math.round(ic.height || 14));
          return `      <div class="editable-layer" style="${escapeHtml(styleAttr)};gap:${gapPx}px" data-field-id="${escapeHtml(f.id)}" data-field-type="${escapeHtml(f.type)}"><img src="${ic.dataUrl}" alt="" width="${icW}" height="${icH}" style="display:block;flex-shrink:0;pointer-events:none;user-select:none;" /><span contenteditable="true" spellcheck="false" style="outline:none;">${escapeHtml(f.text)}</span></div>`;
        }

        return `      <div class="editable-layer" contenteditable="true" spellcheck="false" data-field-id="${escapeHtml(f.id)}" data-field-type="${escapeHtml(f.type)}" style="${escapeHtml(styleAttr)}">${escapeHtml(f.text)}</div>`;
      })
      .join("\n");

    const financialLockedBanner = fin.isFinancial
      ? `      <div class="sample-lock-ribbon top" contenteditable="false" aria-label="${REQUIRED_WATERMARK_TEXT}">${REQUIRED_WATERMARK_TEXT}</div>
      <div class="sample-lock-ribbon bottom" contenteditable="false" aria-label="${REQUIRED_WATERMARK_TEXT}">${REQUIRED_WATERMARK_TEXT}</div>`
      : "";

    const htmlDoc = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${escapeHtml(baseName)} — Editable Design</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 24px;
      background: #0f172a;
      color: #f1f5f9;
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 16px;
    }
    .export-toolbar {
      display: flex;
      align-items: center;
      gap: 12px;
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 10px;
      padding: 10px 16px;
      font-size: 13px;
    }
    .export-toolbar button {
      background: #3b82f6;
      color: #fff;
      border: none;
      border-radius: 6px;
      padding: 6px 12px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
    }
    .export-toolbar button.secondary {
      background: #334155;
    }
    .design-stage {
      position: relative;
      width: ${state.width}px;
      height: ${state.height}px;
      max-width: 100%;
      overflow: hidden;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5);
      background-image: url("${baseImageDataUrl}");
      background-size: 100% 100%;
      background-repeat: no-repeat;
    }
    .editable-layer {
      position: absolute;
      display: flex;
      align-items: center;
      line-height: 1.05;
      white-space: pre;
      outline: none;
      border-radius: 3px;
      cursor: text;
      transition: box-shadow 0.12s ease;
    }
    .show-guides .editable-layer {
      box-shadow: 0 0 0 1px rgba(59, 130, 246, 0.45);
    }
    .editable-layer:hover {
      box-shadow: 0 0 0 1.5px rgba(59, 130, 246, 0.75);
    }
    .editable-layer:focus {
      box-shadow: 0 0 0 2px #3b82f6;
      background: rgba(59, 130, 246, 0.08);
    }
    .sample-lock-ribbon {
      position: absolute;
      left: 0;
      right: 0;
      z-index: 9999;
      background: rgba(153, 27, 27, 0.94);
      color: #fef3c7;
      font-weight: 700;
      font-size: 13px;
      letter-spacing: 0.06em;
      text-align: center;
      padding: 6px 12px;
      pointer-events: none;
      user-select: none;
    }
    .sample-lock-ribbon.top { top: 0; }
    .sample-lock-ribbon.bottom { bottom: 0; }
    @media print {
      body { background: #fff; padding: 0; }
      .export-toolbar { display: none; }
      .design-stage { box-shadow: none; }
      .editable-layer { box-shadow: none !important; background: transparent !important; }
    }
  </style>
</head>
<body>
  <div class="export-toolbar">
    <span>Click any text layer on the design to edit inline.</span>
    <button type="button" class="secondary" onclick="document.getElementById('stage').classList.toggle('show-guides')">Toggle Guides</button>
    <button type="button" onclick="window.print()">Print / Save PDF</button>
  </div>
  <div id="stage" class="design-stage show-guides">
${layersHtml}
${financialLockedBanner}
  </div>
</body>
</html>`;

    const blob = new Blob([htmlDoc], { type: "text/html;charset=utf-8" });
    triggerDownload(blob, `${baseName}-editable.html`);
  }

  // ---------- Event Wiring ----------

  function hitTestField(px, py) {
    // Check in reverse order so smaller/newer overlapping boxes win cleanly
    for (let i = state.fields.length - 1; i >= 0; i--) {
      const f = state.fields[i];
      const b = f.fullBox || f.box;
      const pad = 6;
      const x1 = b.x + f.offsetX - pad;
      const y1 = b.y + f.offsetY - pad;
      const x2 = x1 + b.width + pad * 2;
      const y2 = y1 + b.height + pad * 2;
      if (px >= x1 && px <= x2 && py >= y1 && py <= y2) {
        return f;
      }
    }
    return null;
  }

  function saveEditedImage() {
    if (!state.imageEl || state.isScanning) return;
    closeInlineCanvasEditor(true);
    pushHistory(true);
    const isJpg = /\.(jpe?g)$/i.test(state.fileName || "");
    exportRaster(isJpg ? "jpg" : "png");
  }

  function bindEvents() {
    el.uploadBtn.addEventListener("click", () => el.fileInput.click());
    el.dropzoneBrowseBtn.addEventListener("click", (evt) => {
      evt.stopPropagation();
      el.fileInput.click();
    });
    el.dropzone.addEventListener("click", () => el.fileInput.click());
    el.dropzone.addEventListener("keydown", (evt) => {
      if (evt.key === "Enter" || evt.key === " ") {
        evt.preventDefault();
        el.fileInput.click();
      }
    });

    el.fileInput.addEventListener("change", () => {
      const file = el.fileInput.files?.[0];
      if (file) {
        loadUploadedFile(file);
        el.fileInput.value = "";
      }
    });

    // Global drag-and-drop image upload
    ["dragenter", "dragover"].forEach((evName) => {
      document.addEventListener(evName, (evt) => {
        evt.preventDefault();
        el.dropzone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((evName) => {
      document.addEventListener(evName, (evt) => {
        evt.preventDefault();
        el.dropzone.classList.remove("dragover");
      });
    });
    document.addEventListener("drop", (evt) => {
      const file = evt.dataTransfer?.files?.[0];
      if (file) loadUploadedFile(file);
    });

    // Paste image from clipboard
    document.addEventListener("paste", (evt) => {
      const items = evt.clipboardData?.items;
      if (!items) return;
      for (const item of items) {
        if (item.type && item.type.startsWith("image/")) {
          const file = item.getAsFile();
          if (file) {
            loadUploadedFile(file);
            break;
          }
        }
      }
    });

    // Sample gallery buttons
    document.querySelectorAll("[data-sample]").forEach((btn) => {
      btn.addEventListener("click", () => loadSampleDesign(btn.dataset.sample));
    });

    el.alertDismiss.addEventListener("click", hideAlert);
    el.undoBtn.addEventListener("click", undo);
    el.redoBtn.addEventListener("click", redo);
    el.resetAllBtn.addEventListener("click", resetAllFields);
    el.rescanBtn.addEventListener("click", () =>
      runOcrOnCurrentFile({ preserveSamplePolicy: !state.isUserUpload })
    );

    el.toggleGuidesBtn.addEventListener("click", () => {
      state.showGuides = !state.showGuides;
      updateToolbarState();
      renderCanvas();
    });

    el.compareBtn.addEventListener("click", () => {
      closeInlineCanvasEditor(true);
      state.compareOriginal = !state.compareOriginal;
      updateToolbarState();
      renderCanvas();
    });

    el.addRegionBtn.addEventListener("click", () => {
      closeInlineCanvasEditor(true);
      state.drawMode = !state.drawMode;
      state.drawStart = null;
      state.drawCurrent = null;
      updateToolbarState();
      renderCanvas();
    });

    el.zoomInBtn.addEventListener("click", () => setZoom(state.zoom + 0.15));
    el.zoomOutBtn.addEventListener("click", () => setZoom(state.zoom - 0.15));
    el.zoomFitBtn.addEventListener("click", computeFitZoom);

    el.exportPngBtn.addEventListener("click", () => exportRaster("png"));
    el.exportJpgBtn.addEventListener("click", () => exportRaster("jpg"));
    el.exportHtmlBtn.addEventListener("click", exportEditableHtml);
    if (el.saveChangesBtn) el.saveChangesBtn.addEventListener("click", saveEditedImage);
    if (el.sidebarSaveBtn) el.sidebarSaveBtn.addEventListener("click", saveEditedImage);

    // Filter chips & search
    el.typeFilterBar.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        el.typeFilterBar.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        state.filterType = chip.dataset.filter;
        renderFieldsList();
      });
    });

    el.fieldSearchInput.addEventListener("input", (evt) => {
      state.searchQuery = evt.target.value;
      renderFieldsList();
    });

    // Canvas mouse interactions
    el.canvas.addEventListener("mousemove", (evt) => {
      if (!state.imageEl) return;
      const pt = canvasCoordsFromEvent(evt);

      if (state.drawMode && state.drawStart) {
        state.drawCurrent = pt;
        renderCanvas();
        return;
      }

      if (state.drawMode) return;
      const hit = hitTestField(pt.x, pt.y);
      const nextHover = hit ? hit.id : null;
      el.canvas.style.cursor = hit ? "pointer" : "default";
      if (nextHover !== state.hoveredFieldId) {
        state.hoveredFieldId = nextHover;
        renderCanvas();
      }
    });

    el.canvas.addEventListener("mouseleave", () => {
      if (state.hoveredFieldId) {
        state.hoveredFieldId = null;
        renderCanvas();
      }
    });

    el.canvas.addEventListener("mousedown", (evt) => {
      if (!state.imageEl) return;
      closeInlineCanvasEditor(true);
      const pt = canvasCoordsFromEvent(evt);

      if (state.drawMode) {
        state.drawStart = pt;
        state.drawCurrent = pt;
        renderCanvas();
        return;
      }

      const hit = hitTestField(pt.x, pt.y);
      if (hit) {
        selectField(hit.id, true);
      } else {
        selectField(null, false);
      }
    });

    window.addEventListener("mouseup", () => {
      if (state.drawMode && state.drawStart && state.drawCurrent) {
        const x = Math.min(state.drawStart.x, state.drawCurrent.x);
        const y = Math.min(state.drawStart.y, state.drawCurrent.y);
        const w = Math.abs(state.drawCurrent.x - state.drawStart.x);
        const h = Math.abs(state.drawCurrent.y - state.drawStart.y);
        state.drawStart = null;
        state.drawCurrent = null;
        if (w >= 14 && h >= 10) {
          createManualRegion(x, y, w, h);
        } else {
          renderCanvas();
        }
      }
    });

    el.canvas.addEventListener("dblclick", (evt) => {
      if (!state.imageEl || state.drawMode || state.compareOriginal) return;
      const pt = canvasCoordsFromEvent(evt);
      const hit = hitTestField(pt.x, pt.y);
      if (hit) {
        selectField(hit.id, true);
        openInlineCanvasEditor(hit);
      }
    });

    // Inline canvas editor events
    el.inlineCanvasInput.addEventListener("input", (evt) => {
      const fieldId = evt.target.dataset.fieldId;
      if (fieldId) updateFieldText(fieldId, evt.target.value, true);
    });
    el.inlineCanvasInput.addEventListener("keydown", (evt) => {
      if (evt.key === "Enter") {
        evt.preventDefault();
        closeInlineCanvasEditor(true);
      } else if (evt.key === "Escape") {
        evt.preventDefault();
        closeInlineCanvasEditor(false);
      }
    });
    el.inlineCanvasInput.addEventListener("blur", () => closeInlineCanvasEditor(true));

    // Inspector controls
    el.propText.addEventListener("input", (evt) => {
      if (state.selectedFieldId) {
        updateFieldText(state.selectedFieldId, evt.target.value, true);
      }
    });
    el.propFontFamily.addEventListener("change", (evt) =>
      updateSelectedFieldStyle({ fontFamily: evt.target.value })
    );
    el.propFontWeight.addEventListener("change", (evt) =>
      updateSelectedFieldStyle({ fontWeight: evt.target.value })
    );
    el.propFontSize.addEventListener("input", (evt) =>
      updateSelectedFieldStyle({ fontSize: evt.target.value }, false)
    );
    el.propColor.addEventListener("input", (evt) => {
      el.propColorHex.value = evt.target.value;
      updateSelectedFieldStyle({ color: evt.target.value }, false);
    });
    el.propColorHex.addEventListener("change", (evt) => {
      const val = evt.target.value.trim();
      if (/^#[0-9a-fA-F]{6}$/.test(val)) {
        updateSelectedFieldStyle({ color: val });
      }
    });
    el.propAlignGroup.querySelectorAll("button").forEach((btn) => {
      btn.addEventListener("click", () =>
        updateSelectedFieldStyle({ align: btn.dataset.align })
      );
    });
    el.propBgMode.addEventListener("change", (evt) =>
      updateSelectedFieldStyle({ bgMode: evt.target.value })
    );
    el.propOffsetX.addEventListener("input", (evt) =>
      updateSelectedFieldStyle({ offsetX: evt.target.value }, false)
    );
    el.propOffsetY.addEventListener("input", (evt) =>
      updateSelectedFieldStyle({ offsetY: evt.target.value }, false)
    );
    el.propBgColor.addEventListener("input", (evt) => {
      el.propBgColorHex.value = evt.target.value;
      updateSelectedFieldStyle({ backgroundColor: evt.target.value }, false);
    });
    el.propBgColorHex.addEventListener("change", (evt) => {
      const val = evt.target.value.trim();
      if (/^#[0-9a-fA-F]{6}$/.test(val)) {
        updateSelectedFieldStyle({ backgroundColor: val });
      }
    });
    el.resetFieldBtn.addEventListener("click", () => {
      if (state.selectedFieldId) resetSingleField(state.selectedFieldId);
    });

    // Global keyboard shortcuts
    document.addEventListener("keydown", (evt) => {
      const mod = evt.ctrlKey || evt.metaKey;
      const inEditable =
        evt.target &&
        (evt.target.tagName === "INPUT" ||
          evt.target.tagName === "TEXTAREA" ||
          evt.target.tagName === "SELECT");

      if (evt.key === "Escape" && state.drawMode) {
        state.drawMode = false;
        state.drawStart = null;
        state.drawCurrent = null;
        updateToolbarState();
        renderCanvas();
        return;
      }

      if (mod && evt.key.toLowerCase() === "s") {
        if (state.imageEl && !state.isScanning) {
          evt.preventDefault();
          saveEditedImage();
        }
        return;
      }

      if (mod && evt.key.toLowerCase() === "z" && !inEditable) {
        evt.preventDefault();
        if (evt.shiftKey) redo();
        else undo();
      } else if (mod && evt.key.toLowerCase() === "y" && !inEditable) {
        evt.preventDefault();
        redo();
      }
    });

    window.addEventListener("resize", () => {
      if (state.imageEl && Math.abs(state.zoom - state.fitZoom) < 0.02) {
        computeFitZoom();
      }
    });
  }

  // Initialize
  bindEvents();
  checkBackendHealth();
  updateToolbarState();
})();
