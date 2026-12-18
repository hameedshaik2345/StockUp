from __future__ import annotations

import hashlib
import logging
import re
import shutil
import uuid
from datetime import date
from pathlib import Path
from typing import Any

import cv2
import fitz  # PyMuPDF
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.entities import Distributor, PriceHistory, Product, PurchaseInvoice

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
_rapid_ocr_instance: RapidOCR | None = None


def get_rapid_ocr() -> RapidOCR:
    global _rapid_ocr_instance
    if _rapid_ocr_instance is None:
        _rapid_ocr_instance = RapidOCR()
    return _rapid_ocr_instance


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def preprocess_image_for_ocr(img_bgr: np.ndarray) -> np.ndarray:
    """Enhance scanned document contrast and scale small images for cleaner OCR."""
    h, w = img_bgr.shape[:2]
    if max(h, w) < 1200:
        scale = 1200.0 / max(h, w)
        img_bgr = cv2.resize(img_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    return cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)


def _extract_lines_with_rapidocr(img_bgr: np.ndarray) -> tuple[list[dict[str, Any]], float]:
    ocr = get_rapid_ocr()
    processed = preprocess_image_for_ocr(img_bgr)
    result, _ = ocr(processed)
    if not result:
        # Try raw image as fallback
        result, _ = ocr(img_bgr)
    lines: list[dict[str, Any]] = []
    confs: list[float] = []
    if result:
        for item in result:
            box, text, conf = item[0], str(item[1]).strip(), float(item[2])
            y_center = float(np.mean([pt[1] for pt in box]))
            x_left = float(min(pt[0] for pt in box))
            lines.append({"text": text, "conf": conf, "x": x_left, "y": y_center})
            confs.append(conf)
    avg_conf = round(float(np.mean(confs)), 3) if confs else 0.0
    return lines, avg_conf


def _group_ocr_lines_into_rows(lines: list[dict[str, Any]], y_tol: float = 16.0) -> list[str]:
    """Group OCR bounding boxes sharing similar y-coordinates into reading-order text rows."""
    if not lines:
        return []
    sorted_lines = sorted(lines, key=lambda r: (r["y"], r["x"]))
    rows: list[list[dict[str, Any]]] = []
    for item in sorted_lines:
        if not rows or abs(item["y"] - rows[-1][0]["y"]) > y_tol:
            rows.append([item])
        else:
            rows[-1].append(item)
    text_rows: list[str] = []
    for row in rows:
        row_sorted = sorted(row, key=lambda r: r["x"])
        text_rows.append("  ".join(r["text"] for r in row_sorted))
    return text_rows


def extract_text_from_document(file_path: Path) -> dict[str, Any]:
    """Extract ordered text lines and confidence from PDF, JPG, or PNG."""
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        doc = fitz.open(str(file_path))
        page_texts: list[str] = []
        for page in doc:
            txt = page.get_text("text") or ""
            if txt.strip():
                page_texts.append(txt)
        combined = "\n".join(page_texts).strip()
        if len(combined) >= 40:
            rows = [line.strip() for line in combined.splitlines() if line.strip()]
            return {
                "engine": "PyMuPDF (PDF text extraction)",
                "confidence": 0.99,
                "rows": rows,
                "raw_text": combined,
            }
        # Scanned PDF fallback: render page 1 at 200 DPI and run RapidOCR
        if len(doc) > 0:
            pix = doc[0].get_pixmap(dpi=200)
            img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            img_bgr = cv2.cvtColor(img_arr, cv2.COLOR_RGB2BGR if pix.n == 3 else cv2.COLOR_RGBA2BGR)
            lines, conf = _extract_lines_with_rapidocr(img_bgr)
            rows = _group_ocr_lines_into_rows(lines)
            return {
                "engine": "RapidOCR + PyMuPDF (Scanned PDF)",
                "confidence": conf,
                "rows": rows,
                "raw_text": "\n".join(rows),
            }
        return {"engine": "PyMuPDF", "confidence": 0.0, "rows": [], "raw_text": ""}

    # Image file (JPG / PNG)
    pil_img = Image.open(file_path).convert("RGB")
    img_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    # Optional Tesseract if explicitly configured and installed
    if settings.OCR_ENGINE == "tesseract" and (settings.TESSERACT_CMD or shutil.which("tesseract")):
        import pytesseract

        if settings.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
        raw = pytesseract.image_to_string(pil_img)
        rows = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        return {"engine": "Tesseract OCR", "confidence": 0.88, "rows": rows, "raw_text": raw}

    lines, conf = _extract_lines_with_rapidocr(img_bgr)
    rows = _group_ocr_lines_into_rows(lines)
    return {
        "engine": "RapidOCR (ONNX Open-Source OCR) + OpenCV",
        "confidence": conf,
        "rows": rows,
        "raw_text": "\n".join(rows),
    }


def _clean_amount(token: str) -> float | None:
    cleaned = re.sub(r"[^\d.]", "", token.replace(",", ""))
    if not cleaned:
        return None
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None


def _normalize_tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _match_product(name: str, store_products: list[Product]) -> Product | None:
    target_tokens = _normalize_tokens(name)
    if not target_tokens:
        return None
    best_prod: Product | None = None
    best_score = 0.0
    for prod in store_products:
        prod_tokens = _normalize_tokens(prod.product_name)
        if not prod_tokens:
            continue
        inter = len(target_tokens & prod_tokens)
        union = len(target_tokens | prod_tokens)
        jaccard = inter / union if union else 0.0
        # Boost exact substring match
        if name.lower().strip() == prod.product_name.lower().strip():
            return prod
        if prod.product_name.lower() in name.lower() or name.lower() in prod.product_name.lower():
            jaccard += 0.35
        if jaccard > best_score:
            best_score = jaccard
            best_prod = prod
    return best_prod if best_score >= 0.35 else None


def parse_invoice_fields(
    rows: list[str],
    raw_text: str,
    db: Session,
    store_id: str,
) -> dict[str, Any]:
    """Parse structured distributor invoice metadata and line items from extracted text rows."""
    distributors = db.scalars(select(Distributor)).all()
    store_products = db.scalars(select(Product).where(Product.store_id == store_id)).all()

    # 1. Distributor name
    distributor_name = ""
    for dist in distributors:
        if dist.name.lower() in raw_text.lower():
            distributor_name = dist.name
            break
    if not distributor_name:
        for row in rows[:6]:
            low = row.lower()
            if any(k in low for k in ("synthetic", "gstin", "bill to", "invoice", "product")):
                continue
            if len(row.strip()) >= 5:
                distributor_name = row.strip()
                break

    # 2. Invoice number
    invoice_number = ""
    inv_match = re.search(
        r"invoice\s*(?:no|number|#)?\s*[:\-]?\s*([A-Z0-9\-\/]{4,})",
        raw_text,
        flags=re.IGNORECASE,
    )
    if inv_match:
        candidate = inv_match.group(1).strip()
        if "NOT" not in candidate.upper() and "PROVIDED" not in candidate.upper():
            invoice_number = candidate

    # 3. Invoice date
    invoice_date = ""
    date_match = re.search(r"(\d{4}-\d{2}-\d{2}|\d{2}[\/\-]\d{2}[\/\-]\d{4})", raw_text)
    if date_match:
        raw_dt = date_match.group(1)
        if "-" in raw_dt and len(raw_dt.split("-")[0]) == 4:
            invoice_date = raw_dt
        else:
            parts = re.split(r"[\/\-]", raw_dt)
            if len(parts) == 3:
                invoice_date = f"{parts[2]}-{parts[1]}-{parts[0]}"

    # 4. Line items: look for rows with product text + qty + unit_price + line_total
    # Works both for grouped OCR rows ("Name  20  Rs. 275.00  Rs. 5500.00") and sequential PDF lines
    items: list[dict[str, Any]] = []
    # Try grouped row regex first
    row_pattern = re.compile(
        r"^(.+?)\s+(\d{1,5})\s+(?:Rs\.?|INR|₹)?\s*([\d,]+\.\d{1,2}|\d+)\s+(?:Rs\.?|INR|₹)?\s*([\d,]+\.\d{1,2}|\d+)$",
        flags=re.IGNORECASE,
    )
    skip_words = ("subtotal", "total", "gst", "tax", "invoice", "gstin", "synthetic", "bill to", "qty", "unit price")

    used_indices: set[int] = set()
    for idx, row in enumerate(rows):
        low = row.lower()
        if any(sw in low for sw in skip_words):
            continue
        m = row_pattern.match(row.strip())
        if m:
            p_name = m.group(1).strip()
            qty = int(m.group(2))
            u_price = _clean_amount(m.group(3)) or 0.0
            l_total = _clean_amount(m.group(4)) or round(qty * u_price, 2)
            if qty > 0 and u_price > 0:
                items.append(
                    {
                        "product_name": p_name,
                        "quantity": qty,
                        "unit_price": u_price,
                        "line_total": l_total,
                    }
                )
                used_indices.add(idx)

    # Sequential PDF line fallback (PyMuPDF emits each table cell on its own line)
    if not items:
        clean_lines = [r.strip() for r in rows if r.strip()]
        i = 0
        while i + 3 < len(clean_lines):
            c_name = clean_lines[i]
            c_qty = clean_lines[i + 1]
            c_price = clean_lines[i + 2]
            c_total = clean_lines[i + 3]
            if (
                not any(sw in c_name.lower() for sw in skip_words)
                and re.fullmatch(r"\d{1,5}", c_qty)
                and re.search(r"^(?:Rs\.?|INR|₹)?\s*[\d,]+\.\d{1,2}$", c_price, re.I)
                and re.search(r"^(?:Rs\.?|INR|₹)?\s*[\d,]+\.\d{1,2}$", c_total, re.I)
            ):
                qty = int(c_qty)
                u_price = _clean_amount(c_price) or 0.0
                l_total = _clean_amount(c_total) or round(qty * u_price, 2)
                items.append(
                    {
                        "product_name": c_name,
                        "quantity": qty,
                        "unit_price": u_price,
                        "line_total": l_total,
                    }
                )
                i += 4
            else:
                i += 1

    # 5. Subtotal, Tax, Total Amount
    subtotal: float | None = None
    tax_amount: float | None = None
    total_amount: float | None = None

    for idx, row in enumerate(rows):
        low = row.lower()
        amt_matches = re.findall(r"(?:Rs\.?|INR|₹)?\s*([\d,]+\.\d{2})", row, flags=re.IGNORECASE)
        next_amt = []
        if not amt_matches and idx + 1 < len(rows):
            next_amt = re.findall(r"^(?:Rs\.?|INR|₹)?\s*([\d,]+\.\d{2})$", rows[idx + 1].strip(), flags=re.IGNORECASE)
        val_str = amt_matches[-1] if amt_matches else (next_amt[0] if next_amt else None)
        val = _clean_amount(val_str) if val_str else None

        if "subtotal" in low and val is not None:
            subtotal = val
        elif ("gst" in low or "tax" in low) and "gstin" not in low and "tax invoice" not in low and val is not None:
            tax_amount = val
        elif "total amount" in low and val is not None:
            total_amount = val

    computed_subtotal = round(sum(it["quantity"] * it["unit_price"] for it in items), 2)
    if subtotal is None and items:
        subtotal = computed_subtotal
    if total_amount is None and subtotal is not None:
        total_amount = round(subtotal + (tax_amount or 0.0), 2)

    # Match items to store products and compare purchase prices
    enriched_items: list[dict[str, Any]] = []
    price_alerts: list[str] = []
    for it in items:
        matched = _match_product(it["product_name"], store_products)
        prev_price = None
        pct_diff = None
        if matched:
            prev_price = round(float(matched.purchase_price), 2)
            if prev_price > 0:
                pct_diff = round(((it["unit_price"] - prev_price) / prev_price) * 100.0, 2)
                if abs(pct_diff) >= 3.0:
                    direction = "higher" if pct_diff > 0 else "lower"
                    price_alerts.append(
                        f"Price variance for {matched.product_name}: invoice unit price INR {it['unit_price']:.2f} "
                        f"is {abs(pct_diff):.1f}% {direction} than previous purchase price (INR {prev_price:.2f})."
                    )
        enriched_items.append(
            {
                **it,
                "matched_product_id": matched.product_id if matched else None,
                "matched_product_name": matched.product_name if matched else None,
                "previous_purchase_price": prev_price,
                "price_change_pct": pct_diff,
            }
        )

    return {
        "distributor_name": distributor_name,
        "invoice_number": invoice_number,
        "invoice_date": invoice_date or date.today().isoformat(),
        "invoice_date_detected": bool(invoice_date),
        "subtotal": subtotal or 0.0,
        "tax_amount": tax_amount if tax_amount is not None else 0.0,
        "tax_detected": tax_amount is not None,
        "total_amount": total_amount or 0.0,
        "items": enriched_items,
        "price_alerts": price_alerts,
    }


def run_consistency_checks(
    db: Session,
    store_id: str,
    file_hash: str,
    parsed: dict[str, Any],
) -> dict[str, Any]:
    """
    Perform automated document consistency checks.
    Note: Consistency checks validate internal math, missing fields, duplicate uploads,
    and historical price variance; they do NOT certify legal or tax authenticity.
    """
    warnings: list[str] = []
    errors: list[str] = []

    # 1. Duplicate file hash check
    dup_hash = db.scalar(
        select(PurchaseInvoice).where(
            PurchaseInvoice.store_id == store_id,
            PurchaseInvoice.file_hash == file_hash,
        )
    )
    is_duplicate_hash = dup_hash is not None
    if dup_hash:
        errors.append(
            f"Duplicate file detected: identical SHA-256 hash matches previously saved invoice {dup_hash.invoice_number or dup_hash.invoice_id} ({dup_hash.invoice_date})."
        )

    # 2. Duplicate invoice number check
    inv_num = parsed.get("invoice_number", "").strip()
    is_duplicate_number = False
    if inv_num:
        dup_num = db.scalar(
            select(PurchaseInvoice).where(
                PurchaseInvoice.store_id == store_id,
                PurchaseInvoice.invoice_number == inv_num,
            )
        )
        if dup_num:
            is_duplicate_number = True
            errors.append(
                f"Duplicate invoice number '{inv_num}' already exists in your store ledger (Invoice ID: {dup_num.invoice_id})."
            )

    # 3. Missing-field warnings
    if not parsed.get("distributor_name"):
        warnings.append("Missing distributor name: please enter or verify the supplier name.")
    if not inv_num:
        warnings.append("Missing invoice number: document does not clearly specify an invoice number.")
    if not parsed.get("invoice_date_detected"):
        warnings.append("Invoice date not detected clearly: defaulted to today's date; please verify.")
    if not parsed.get("tax_detected"):
        warnings.append("Tax / GST breakdown missing: verify whether tax is inclusive or exempt.")
    if not parsed.get("items"):
        warnings.append("No line items could be automatically parsed; please add items manually before saving.")

    # 4. Arithmetic inconsistency detection
    items = parsed.get("items", [])
    computed_subtotal = round(sum(float(i["quantity"]) * float(i["unit_price"]) for i in items), 2)
    extracted_subtotal = round(float(parsed.get("subtotal") or 0.0), 2)
    tax_amt = round(float(parsed.get("tax_amount") or 0.0), 2)
    extracted_total = round(float(parsed.get("total_amount") or 0.0), 2)
    expected_total = round(computed_subtotal + tax_amt, 2)

    arithmetic_mismatch = False
    if items and abs(computed_subtotal - extracted_subtotal) > 2.0:
        arithmetic_mismatch = True
        warnings.append(
            f"Subtotal arithmetic mismatch: sum of line items is INR {computed_subtotal:.2f}, but document subtotal reads INR {extracted_subtotal:.2f}."
        )
    if items and abs(expected_total - extracted_total) > 2.0:
        arithmetic_mismatch = True
        diff = round(extracted_total - expected_total, 2)
        warnings.append(
            f"Total arithmetic inconsistency: computed Subtotal + Tax is INR {expected_total:.2f}, while document Total reads INR {extracted_total:.2f} (difference: INR {diff:+.2f})."
        )

    for alert in parsed.get("price_alerts", []):
        warnings.append(alert)

    return {
        "is_duplicate": is_duplicate_hash or is_duplicate_number,
        "is_duplicate_hash": is_duplicate_hash,
        "is_duplicate_number": is_duplicate_number,
        "arithmetic_mismatch": arithmetic_mismatch,
        "computed_subtotal": computed_subtotal,
        "expected_total": expected_total,
        "errors": errors,
        "warnings": warnings,
        "verification_disclaimer": (
            "These automated checks verify internal arithmetic, duplicate uploads, missing fields, "
            "and historical price consistency. They do not verify legal tax authenticity or GST filing status."
        ),
    }


def save_uploaded_invoice_file(filename: str, content: bytes) -> tuple[Path, str]:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: JPG, PNG, PDF.")
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValueError(f"File size exceeds {settings.MAX_UPLOAD_SIZE_MB} MB upload limit.")

    file_hash = compute_sha256(content)
    safe_name = f"{uuid.uuid4().hex[:12]}_{Path(filename).name}"
    dest = settings.UPLOAD_DIR / safe_name
    dest.write_bytes(content)
    return dest, file_hash
