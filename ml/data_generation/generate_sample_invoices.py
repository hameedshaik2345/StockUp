"""
Generate 6 downloadable fictional distributor sample invoices in data/sample_invoices/:
- sample_invoice_1_standard.png (Clean standard PNG invoice, matches Store 1 catalog)
- sample_invoice_2_price_hike.png (PNG invoice with supplier price hike on Oil & Dal)
- sample_invoice_3_arithmetic_error.jpg (Slightly rotated JPG scan with intentional total mismatch)
- sample_invoice_4_missing_tax.jpg (JPG scan missing GST/Tax field & invoice number warning)
- sample_invoice_5_dairy_restock.pdf (Vector PDF invoice for dairy & beverage restock)
- sample_invoice_6_grains_bulk.pdf (Vector PDF invoice for rice & sugar bulk restock)

Every invoice is explicitly watermarked: "SYNTHETIC DEMO DOCUMENT - NOT A REAL TAX INVOICE".
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


SAMPLE_SPECS: list[dict[str, Any]] = [
    {
        "filename": "sample_invoice_1_standard.png",
        "title": "Standard Restock Invoice (PNG)",
        "description": "Clean distributor invoice for oil, rice, and sugar matching existing store SKUs.",
        "format": "PNG",
        "distributor": "Deccan Agro Distributors Pvt Ltd",
        "gstin": "29AABCD1101A1Z1",
        "invoice_number": "DEMO-INV-2026-901",
        "invoice_date": "2026-12-18",
        "items": [
            {"name": "Sona Masoori Rice 5kg", "qty": 20, "unit_price": 275.00},
            {"name": "Parry's Pure White Sugar 1kg", "qty": 45, "unit_price": 44.00},
            {"name": "Tata Sampann Toor Dal 1kg", "qty": 25, "unit_price": 156.00},
        ],
        "tax_rate": 0.05,
        "force_total_override": None,
        "omit_tax_line": False,
        "omit_invoice_number": False,
    },
    {
        "filename": "sample_invoice_2_price_hike.png",
        "title": "Supplier Price Hike Invoice (PNG)",
        "description": "Shows a +14% supplier price increase on Sunflower Oil & Groundnut Oil to test price variance alerts.",
        "format": "PNG",
        "distributor": "Nandi Oils & Grains Wholesale",
        "gstin": "29AABCN2202B1Z2",
        "invoice_number": "DEMO-INV-2026-902",
        "invoice_date": "2026-12-18",
        "items": [
            {"name": "Fortune Sunlite Refined Oil 1L", "qty": 30, "unit_price": 162.00},
            {"name": "Gold Winner Sunflower Oil 1L", "qty": 25, "unit_price": 158.00},
            {"name": "Gemini Groundnut Oil 1L", "qty": 15, "unit_price": 208.00},
        ],
        "tax_rate": 0.05,
        "force_total_override": None,
        "omit_tax_line": False,
        "omit_invoice_number": False,
    },
    {
        "filename": "sample_invoice_3_arithmetic_error.jpg",
        "title": "Arithmetic Discrepancy Scan (JPG)",
        "description": "Simulated scanned JPG with an intentional Rs. 450 total overcharge to test arithmetic verification.",
        "format": "JPG",
        "distributor": "Bengaluru FMCG Supply Co.",
        "gstin": "29AABCB4404D1Z4",
        "invoice_number": "DEMO-INV-2026-903",
        "invoice_date": "2026-12-17",
        "items": [
            {"name": "Parle-G Gold Biscuits 250g", "qty": 60, "unit_price": 21.00},
            {"name": "Lay's India's Magic Masala 50g", "qty": 80, "unit_price": 16.50},
            {"name": "Lifebuoy Total Soap 125g", "qty": 40, "unit_price": 29.00},
        ],
        "tax_rate": 0.05,
        "force_total_override": 4377.00,  # Computed is 3740 + 187 = 3927.00
        "omit_tax_line": False,
        "omit_invoice_number": False,
    },
    {
        "filename": "sample_invoice_4_missing_tax.jpg",
        "title": "Missing Fields Scan (JPG)",
        "description": "Scanned JPG missing invoice number and tax breakdown to test missing-field warnings.",
        "format": "JPG",
        "distributor": "Vijayanagar Home Care Agencies",
        "gstin": "29AABCV8808H1Z8",
        "invoice_number": "",
        "invoice_date": "2026-12-16",
        "items": [
            {"name": "Surf Excel Quick Wash 1kg", "qty": 24, "unit_price": 118.00},
            {"name": "Vim Dishwash Gel Lemon 500ml", "qty": 30, "unit_price": 92.00},
        ],
        "tax_rate": 0.0,
        "force_total_override": None,
        "omit_tax_line": True,
        "omit_invoice_number": True,
    },
    {
        "filename": "sample_invoice_5_dairy_restock.pdf",
        "title": "Dairy & Beverage Restock (PDF)",
        "description": "Vector PDF distributor invoice for fast-moving dairy and beverage items.",
        "format": "PDF",
        "distributor": "South India Dairy Supply",
        "gstin": "29AABCS5505E1Z5",
        "invoice_number": "DEMO-INV-2026-905",
        "invoice_date": "2026-12-18",
        "items": [
            {"name": "Nandini GoodLife Toned Milk 1L", "qty": 50, "unit_price": 54.00},
            {"name": "Amul Taaza Toned Milk 1L", "qty": 40, "unit_price": 62.00},
            {"name": "Nandini Thick Curd Pouch 500g", "qty": 35, "unit_price": 27.00},
            {"name": "Amul Pasteurised Butter 100g", "qty": 30, "unit_price": 49.00},
        ],
        "tax_rate": 0.05,
        "force_total_override": None,
        "omit_tax_line": False,
        "omit_invoice_number": False,
    },
    {
        "filename": "sample_invoice_6_grains_bulk.pdf",
        "title": "Bulk Beverages & Snacks (PDF)",
        "description": "Vector PDF distributor invoice for tea, coffee, and instant noodles.",
        "format": "PDF",
        "distributor": "Sahyadri Foods Wholesale",
        "gstin": "29AABCS6606F1Z6",
        "invoice_number": "DEMO-INV-2026-906",
        "invoice_date": "2026-12-18",
        "items": [
            {"name": "Tata Tea Gold 500g", "qty": 20, "unit_price": 235.00},
            {"name": "Maggi 2-Minute Masala Noodles 280g", "qty": 45, "unit_price": 48.00},
            {"name": "Maaza Mango Drink 600ml", "qty": 60, "unit_price": 33.00},
        ],
        "tax_rate": 0.05,
        "force_total_override": None,
        "omit_tax_line": False,
        "omit_invoice_number": False,
    },
]


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _render_image_invoice(spec: dict[str, Any], out_path: Path) -> None:
    w, h = 1100, 1450
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)

    f_title = _load_font(34, bold=True)
    f_sub = _load_font(22, bold=True)
    f_body = _load_font(22, bold=False)
    f_bold = _load_font(22, bold=True)
    f_small = _load_font(18, bold=False)

    # Synthetic banner
    draw.rectangle([0, 0, w, 54], fill="#102A43")
    draw.text(
        (40, 14),
        "SYNTHETIC DEMO DOCUMENT - FOR HACKATHON DEMONSTRATION ONLY",
        fill="#FFFFFF",
        font=f_sub,
    )

    # Distributor Header
    y = 85
    draw.text((50, y), spec["distributor"], fill="#102A43", font=f_title)
    y += 45
    draw.text((50, y), f"GSTIN: {spec['gstin']}   |   Bengaluru, Karnataka", fill="#334E68", font=f_small)
    y += 35
    draw.line([(50, y), (w - 50, y)], fill="#CBD5E1", width=2)

    # Invoice metadata
    y += 25
    draw.text((50, y), "Bill To: Sri Lakshmi Kirana & General Store", fill="#102A43", font=f_bold)
    if not spec["omit_invoice_number"]:
        draw.text((640, y), f"Invoice No: {spec['invoice_number']}", fill="#102A43", font=f_bold)
    else:
        draw.text((640, y), "Invoice No: [NOT PROVIDED]", fill="#B91C1C", font=f_bold)

    y += 35
    draw.text((50, y), "Indiranagar, Bengaluru 560038", fill="#486581", font=f_body)
    draw.text((640, y), f"Invoice Date: {spec['invoice_date']}", fill="#102A43", font=f_body)

    # Table Header
    y += 65
    draw.rectangle([50, y, w - 50, y + 48], fill="#EEF2F6")
    draw.text((65, y + 12), "Product Description", fill="#102A43", font=f_bold)
    draw.text((620, y + 12), "Qty", fill="#102A43", font=f_bold)
    draw.text((740, y + 12), "Unit Price", fill="#102A43", font=f_bold)
    draw.text((920, y + 12), "Amount", fill="#102A43", font=f_bold)

    y += 62
    subtotal = 0.0
    for item in spec["items"]:
        line_total = round(item["qty"] * item["unit_price"], 2)
        subtotal += line_total
        draw.text((65, y), item["name"], fill="#102A43", font=f_body)
        draw.text((620, y), str(item["qty"]), fill="#102A43", font=f_body)
        draw.text((740, y), f"Rs. {item['unit_price']:.2f}", fill="#102A43", font=f_body)
        draw.text((910, y), f"Rs. {line_total:.2f}", fill="#102A43", font=f_body)
        y += 42
        draw.line([(50, y), (w - 50, y)], fill="#E2E8F0", width=1)
        y += 16

    # Totals
    y += 35
    tax_amt = round(subtotal * spec["tax_rate"], 2)
    computed_total = round(subtotal + tax_amt, 2)
    displayed_total = (
        spec["force_total_override"]
        if spec["force_total_override"] is not None
        else computed_total
    )

    draw.text((660, y), "Subtotal:", fill="#334E68", font=f_bold)
    draw.text((890, y), f"Rs. {subtotal:.2f}", fill="#102A43", font=f_bold)
    y += 40

    if not spec["omit_tax_line"]:
        draw.text((660, y), "GST (5%):", fill="#334E68", font=f_bold)
        draw.text((890, y), f"Rs. {tax_amt:.2f}", fill="#102A43", font=f_bold)
        y += 40

    draw.rectangle([640, y, w - 50, y + 54], fill="#102A43")
    draw.text((660, y + 14), "Total Amount:", fill="#FFFFFF", font=f_bold)
    draw.text((880, y + 14), f"Rs. {displayed_total:.2f}", fill="#FFFFFF", font=f_bold)

    # Footer watermark
    draw.text(
        (50, h - 80),
        "Synthetic Demo Document generated by StockUp AI. Not a real financial or tax record.",
        fill="#627D98",
        font=f_small,
    )

    if spec["format"] == "JPG":
        # Subtle realistic scan rotation (tiny angle so OCR remains accurate)
        img = img.rotate(0.6, expand=False, fillcolor="white")
        img.save(out_path, format="JPEG", quality=92)
    else:
        img.save(out_path, format="PNG")


def _render_pdf_invoice(spec: dict[str, Any], out_path: Path) -> None:
    c = canvas.Canvas(str(out_path), pagesize=A4)
    width, height = A4

    # Header banner
    c.setFillColor(colors.HexColor("#102A43"))
    c.rect(0, height - 22 * mm, width, 22 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(18 * mm, height - 13 * mm, "SYNTHETIC DEMO DOCUMENT - STOCKUP AI HACKATHON PROTOTYPE")

    # Distributor details
    y = height - 38 * mm
    c.setFillColor(colors.HexColor("#102A43"))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(18 * mm, y, spec["distributor"])

    y -= 7 * mm
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.HexColor("#486581"))
    c.drawString(18 * mm, y, f"GSTIN: {spec['gstin']}  |  Bengaluru, Karnataka")

    y -= 10 * mm
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.line(18 * mm, y, width - 18 * mm, y)

    y -= 10 * mm
    c.setFillColor(colors.HexColor("#102A43"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(18 * mm, y, "Bill To: Sri Lakshmi Kirana & General Store")
    c.drawString(125 * mm, y, f"Invoice No: {spec['invoice_number']}")

    y -= 6 * mm
    c.setFont("Helvetica", 10)
    c.drawString(18 * mm, y, "Indiranagar, Bengaluru 560038")
    c.drawString(125 * mm, y, f"Invoice Date: {spec['invoice_date']}")

    # Table Header
    y -= 14 * mm
    c.setFillColor(colors.HexColor("#EEF2F6"))
    c.rect(18 * mm, y - 3 * mm, width - 36 * mm, 10 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#102A43"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(22 * mm, y, "Product Description")
    c.drawString(115 * mm, y, "Qty")
    c.drawString(135 * mm, y, "Unit Price")
    c.drawString(165 * mm, y, "Amount")

    y -= 11 * mm
    c.setFont("Helvetica", 10)
    subtotal = 0.0
    for item in spec["items"]:
        line_total = round(item["qty"] * item["unit_price"], 2)
        subtotal += line_total
        c.drawString(22 * mm, y, item["name"])
        c.drawString(115 * mm, y, str(item["qty"]))
        c.drawString(135 * mm, y, f"Rs. {item['unit_price']:.2f}")
        c.drawString(165 * mm, y, f"Rs. {line_total:.2f}")
        y -= 4 * mm
        c.setStrokeColor(colors.HexColor("#E2E8F0"))
        c.line(18 * mm, y, width - 18 * mm, y)
        y -= 7 * mm

    tax_amt = round(subtotal * spec["tax_rate"], 2)
    total = round(subtotal + tax_amt, 2)

    y -= 8 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(130 * mm, y, "Subtotal:")
    c.drawString(165 * mm, y, f"Rs. {subtotal:.2f}")
    y -= 7 * mm
    c.drawString(130 * mm, y, "GST (5%):")
    c.drawString(165 * mm, y, f"Rs. {tax_amt:.2f}")
    y -= 10 * mm

    c.setFillColor(colors.HexColor("#102A43"))
    c.rect(126 * mm, y - 3 * mm, width - 144 * mm, 10 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.drawString(130 * mm, y, "Total Amount:")
    c.drawString(165 * mm, y, f"Rs. {total:.2f}")

    c.setFillColor(colors.HexColor("#627D98"))
    c.setFont("Helvetica", 9)
    c.drawString(
        18 * mm,
        20 * mm,
        "Synthetic Demo Document generated by StockUp AI. Not a real tax invoice or financial record.",
    )
    c.save()


def generate_sample_invoices(output_dir: Path) -> list[dict[str, Any]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, Any]] = []
    for spec in SAMPLE_SPECS:
        out_path = output_dir / spec["filename"]
        if spec["format"] == "PDF":
            _render_pdf_invoice(spec, out_path)
        else:
            _render_image_invoice(spec, out_path)

        subtotal = round(sum(i["qty"] * i["unit_price"] for i in spec["items"]), 2)
        tax_amt = round(subtotal * spec["tax_rate"], 2)
        total = spec["force_total_override"] or round(subtotal + tax_amt, 2)
        manifest.append(
            {
                "filename": spec["filename"],
                "title": spec["title"],
                "description": spec["description"],
                "format": spec["format"],
                "distributor": spec["distributor"],
                "invoice_number": spec["invoice_number"],
                "expected_total": total,
                "synthetic_notice": "SYNTHETIC DEMO DOCUMENT",
            }
        )
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "data" / "sample_invoices"
    res = generate_sample_invoices(out)
    print(json.dumps(res, indent=2))
