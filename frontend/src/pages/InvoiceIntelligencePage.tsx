import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  UploadCloud,
  FileText,
  Download,
  Play,
  AlertTriangle,
  CheckCircle2,
  ShieldAlert,
  Plus,
  Trash2,
  Info,
  RefreshCw,
} from 'lucide-react';
import { api, API_BASE_URL, API_ORIGIN, formatINR } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { ExtractedInvoiceLine, OCRResult, SampleInvoiceSpec } from '../types';
import { StatusBadge } from '../components/UI';

interface SavedInvoiceRow {
  invoice_id: string;
  invoice_number: string;
  distributor_name: string;
  invoice_date: string;
  subtotal: number;
  tax_amount: number;
  total_amount: number;
  ocr_confidence: number;
  status: string;
  source: string;
  item_count: number;
  warnings: string[];
}

export const InvoiceIntelligencePage: React.FC = () => {
  const { storeId, addToast } = useDemo();

  const [samples, setSamples] = useState<SampleInvoiceSpec[]>([]);
  const [savedInvoices, setSavedInvoices] = useState<SavedInvoiceRow[]>([]);
  const [dragActive, setDragActive] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [saving, setSaving] = useState(false);

  const [ocrResult, setOcrResult] = useState<OCRResult | null>(null);
  const reviewRef = useRef<HTMLDivElement | null>(null);
  const [distributorName, setDistributorName] = useState('');
  const [invoiceNumber, setInvoiceNumber] = useState('');
  const [invoiceDate, setInvoiceDate] = useState('');
  const [subtotal, setSubtotal] = useState(0);
  const [taxAmount, setTaxAmount] = useState(0);
  const [totalAmount, setTotalAmount] = useState(0);
  const [items, setItems] = useState<ExtractedInvoiceLine[]>([]);

  const loadMetadata = useCallback(async () => {
    try {
      const [sRes, iRes] = await Promise.all([
        api.get<SampleInvoiceSpec[]>('/invoices/samples'),
        api.get<SavedInvoiceRow[]>(`/invoices/${storeId}`),
      ]);
      setSamples(sRes.data);
      setSavedInvoices(iRes.data);
    } catch {
      addToast('error', 'Failed to load invoice metadata.');
    }
  }, [storeId, addToast]);

  useEffect(() => {
    loadMetadata();
  }, [loadMetadata]);

  const hydrateFromOCR = (res: OCRResult) => {
    setOcrResult(res);
    setDistributorName(res.extracted.distributor_name);
    setInvoiceNumber(res.extracted.invoice_number);
    setInvoiceDate(res.extracted.invoice_date);
    setSubtotal(res.extracted.subtotal);
    setTaxAmount(res.extracted.tax_amount);
    setTotalAmount(res.extracted.total_amount);
    setItems(res.extracted.items);
    setTimeout(() => {
      reviewRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 120);
  };

  const handleFileUpload = async (file: File) => {
    setProcessing(true);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api.post<OCRResult>(`/invoices/${storeId}/upload-ocr`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      hydrateFromOCR(res.data);
      addToast('success', `OCR completed for ${file.name}`);
    } catch (err: any) {
      addToast('error', err?.response?.data?.detail || 'Failed to process uploaded invoice.');
    } finally {
      setProcessing(false);
    }
  };

  const handleRunSampleOCR = async (filename: string) => {
    setProcessing(true);
    try {
      const res = await api.post<OCRResult>(
        `/invoices/${storeId}/run-sample-ocr/${encodeURIComponent(filename)}`
      );
      hydrateFromOCR(res.data);
      addToast('success', `OCR extracted fields from ${filename}`);
    } catch (err: any) {
      addToast('error', err?.response?.data?.detail || 'Failed to run OCR on sample invoice.');
    } finally {
      setProcessing(false);
    }
  };

  const handleItemChange = (
    idx: number,
    field: keyof ExtractedInvoiceLine,
    val: string | number
  ) => {
    setItems((prev) => {
      const next = [...prev];
      const updated = { ...next[idx], [field]: val };
      if (field === 'quantity' || field === 'unit_price') {
        updated.line_total = Number((Number(updated.quantity) * Number(updated.unit_price)).toFixed(2));
      }
      next[idx] = updated;
      const newSub = Number(next.reduce((acc, it) => acc + it.line_total, 0).toFixed(2));
      setSubtotal(newSub);
      setTotalAmount(Number((newSub + Number(taxAmount || 0)).toFixed(2)));
      return next;
    });
  };

  const addEmptyLine = () => {
    setItems((prev) => [
      ...prev,
      { product_name: '', quantity: 1, unit_price: 0, line_total: 0 },
    ]);
  };

  const removeLine = (idx: number) => {
    setItems((prev) => {
      const next = prev.filter((_, i) => i !== idx);
      const newSub = Number(next.reduce((acc, it) => acc + it.line_total, 0).toFixed(2));
      setSubtotal(newSub);
      setTotalAmount(Number((newSub + Number(taxAmount || 0)).toFixed(2)));
      return next;
    });
  };

  const handleConfirmSave = async () => {
    if (!ocrResult) return;
    if (!distributorName.trim() || items.length === 0) {
      addToast('warning', 'Distributor name and at least one line item are required.');
      return;
    }
    setSaving(true);
    try {
      const res = await api.post('/invoices/confirm', {
        store_id: storeId,
        distributor_name: distributorName,
        invoice_number: invoiceNumber,
        invoice_date: invoiceDate,
        subtotal,
        tax_amount: taxAmount,
        total_amount: totalAmount,
        file_hash: ocrResult.file_hash,
        file_path: ocrResult.saved_filename,
        ocr_confidence: ocrResult.ocr_confidence,
        warnings: [
          ...ocrResult.consistency_checks.warnings,
          ...ocrResult.consistency_checks.errors,
        ],
        items,
        allow_duplicate_override: false,
      });
      addToast(
        'success',
        `Saved invoice ${res.data.invoice_id} and updated ${res.data.updated_products.length} product stock levels.`
      );
      setOcrResult(null);
      loadMetadata();
    } catch (err: any) {
      addToast('error', err?.response?.data?.detail || 'Could not save verified invoice.');
    } finally {
      setSaving(false);
    }
  };

  const isPdfPreview = ocrResult?.filename.toLowerCase().endsWith('.pdf');
  const computedSub = Number(items.reduce((acc, it) => acc + Number(it.quantity) * Number(it.unit_price), 0).toFixed(2));
  const computedExpectedTotal = Number((computedSub + Number(taxAmount || 0)).toFixed(2));
  const liveMathMismatch = Math.abs(computedExpectedTotal - Number(totalAmount || 0)) > 2;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#102A43]">Invoice Intelligence & OCR</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Upload distributor bills (JPG, PNG, PDF), verify extracted fields side-by-side, catch
          duplicate or arithmetic errors, and update inventory atomically.
        </p>
      </div>

      {/* Upload Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          const f = e.dataTransfer.files?.[0];
          if (f) handleFileUpload(f);
        }}
        className={`bg-white border-2 border-dashed rounded-xl p-7 text-center transition ${
          dragActive ? 'border-[#176BCA] bg-blue-50/40' : 'border-slate-300'
        }`}
      >
        <div className="w-12 h-12 rounded-full bg-blue-50 text-[#176BCA] flex items-center justify-center mx-auto mb-3">
          {processing ? (
            <RefreshCw className="w-6 h-6 animate-spin" />
          ) : (
            <UploadCloud className="w-6 h-6" />
          )}
        </div>
        <div className="text-sm font-semibold text-[#102A43]">
          {processing
            ? 'Running OCR extraction & document consistency checks...'
            : 'Drag & drop a distributor invoice here (JPG, PNG, or PDF)'}
        </div>
        <p className="text-xs text-slate-500 mt-1">
          Max upload size 10 MB • Local open-source RapidOCR + PyMuPDF extraction
        </p>
        <label className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#176BCA] hover:bg-[#1359A8] text-white text-xs font-semibold cursor-pointer transition">
          <UploadCloud className="w-4 h-4" />
          Choose File from Computer
          <input
            type="file"
            accept=".jpg,.jpeg,.png,.pdf"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) handleFileUpload(f);
            }}
          />
        </label>
      </div>

      {/* Synthetic Demo Sample Invoices */}
      <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-sm font-bold text-[#102A43]">
              Downloadable Synthetic Sample Invoices (For Demonstration)
            </h2>
            <p className="text-xs text-slate-500">
              All sample files are fictional synthetic demo documents created for testing OCR, price
              variance, arithmetic checks, and duplicate detection.
            </p>
          </div>
          <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 text-[11px] font-semibold border border-slate-200">
            SYNTHETIC DEMO DOCUMENTS
          </span>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
          {samples.map((s) => (
            <div
              key={s.filename}
              className="p-4 rounded-xl bg-[#F6F8FC] border border-slate-200/80 flex flex-col justify-between gap-3"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-[#102A43] text-white">
                    {s.format}
                  </span>
                  <span className="text-[11px] font-semibold text-[#008F83]">
                    {formatINR(s.expected_total)}
                  </span>
                </div>
                <div className="text-xs font-bold text-[#102A43] mt-2">{s.title}</div>
                <p className="text-[11px] text-slate-600 mt-1 leading-relaxed">{s.description}</p>
              </div>
              <div className="flex items-center gap-2 pt-1">
                <button
                  onClick={() => handleRunSampleOCR(s.filename)}
                  disabled={processing}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#176BCA] hover:bg-[#1359A8] text-white text-xs font-semibold transition disabled:opacity-50"
                >
                  <Play className="w-3.5 h-3.5" /> Run OCR
                </button>
                <a
                  href={`${API_BASE_URL}/invoices/samples/${encodeURIComponent(s.filename)}`}
                  download={s.filename}
                  className="inline-flex items-center justify-center gap-1 px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-medium transition"
                  title="Download sample invoice"
                >
                  <Download className="w-3.5 h-3.5" /> Download
                </a>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Side-by-Side OCR Review */}
      {ocrResult && (
        <div
          ref={reviewRef}
          className="bg-white rounded-xl border border-[#176BCA]/30 shadow-md overflow-hidden"
        >
          <div className="bg-[#102A43] text-white px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <FileText className="w-4 h-4 text-[#38BDF8]" />
              <span className="text-sm font-semibold">
                Review Extracted Invoice: {ocrResult.filename}
              </span>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <span className="px-2.5 py-0.5 rounded-full bg-white/10 text-slate-200">
                Engine: {ocrResult.ocr_engine}
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-[#008F83]/30 text-teal-200 font-semibold">
                OCR Confidence: {Math.round(ocrResult.ocr_confidence * 100)}%
              </span>
            </div>
          </div>

          <div className="grid lg:grid-cols-12 gap-6 p-5">
            {/* Left: Original Document Preview */}
            <div className="lg:col-span-5 space-y-3">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">
                Original Document Preview
              </div>
              <div className="border border-slate-200 rounded-xl bg-slate-50 overflow-hidden h-[520px] flex items-center justify-center">
                {isPdfPreview ? (
                  <iframe
                    src={`${API_ORIGIN}${ocrResult.preview_url}`}
                    title="Uploaded PDF Preview"
                    className="w-full h-full"
                  />
                ) : (
                  <img
                    src={`${API_ORIGIN}${ocrResult.preview_url}`}
                    alt="Uploaded Invoice Preview"
                    className="max-h-full max-w-full object-contain"
                  />
                )}
              </div>
              <div className="text-[11px] text-slate-500 break-all">
                SHA-256: <code className="text-slate-700">{ocrResult.file_hash}</code>
              </div>
            </div>

            {/* Right: Editable Fields & Consistency Checks */}
            <div className="lg:col-span-7 space-y-4">
              {/* Consistency Checks Panel */}
              <div className="rounded-xl border border-slate-200 bg-[#F6F8FC] p-4 space-y-2.5">
                <div className="flex items-center justify-between">
                  <div className="text-xs font-bold text-[#102A43] flex items-center gap-1.5">
                    <ShieldAlert className="w-4 h-4 text-[#176BCA]" />
                    Document Consistency Checks
                  </div>
                  {!ocrResult.consistency_checks.is_duplicate &&
                  !liveMathMismatch &&
                  ocrResult.consistency_checks.warnings.length === 0 ? (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700">
                      <CheckCircle2 className="w-4 h-4" /> All checks passed
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-700">
                      <AlertTriangle className="w-4 h-4" /> Review alerts below
                    </span>
                  )}
                </div>

                {ocrResult.consistency_checks.errors.map((err, i) => (
                  <div
                    key={i}
                    className="text-xs bg-red-50 border border-red-200 text-red-800 rounded-lg px-3 py-2 font-medium"
                  >
                    {err}
                  </div>
                ))}

                {ocrResult.consistency_checks.warnings.map((w, i) => (
                  <div
                    key={i}
                    className="text-xs bg-amber-50 border border-amber-200 text-amber-900 rounded-lg px-3 py-2"
                  >
                    {w}
                  </div>
                ))}

                <p className="text-[11px] text-slate-500 flex items-start gap-1.5 pt-1">
                  <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 text-slate-400" />
                  <span>{ocrResult.consistency_checks.verification_disclaimer}</span>
                </p>
              </div>

              {/* Editable Header Fields */}
              <div className="grid sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Distributor Name
                  </label>
                  <input
                    type="text"
                    value={distributorName}
                    onChange={(e) => setDistributorName(e.target.value)}
                    className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-[#176BCA] focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Invoice Number
                  </label>
                  <input
                    type="text"
                    value={invoiceNumber}
                    onChange={(e) => setInvoiceNumber(e.target.value)}
                    placeholder="Enter if missing"
                    className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-[#176BCA] focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Invoice Date
                  </label>
                  <input
                    type="date"
                    value={invoiceDate}
                    onChange={(e) => setInvoiceDate(e.target.value)}
                    className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-[#176BCA] focus:outline-none"
                  />
                </div>
              </div>

              {/* Line Items Table */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-[#102A43]">
                    Extracted Line Items ({items.length})
                  </span>
                  <button
                    onClick={addEmptyLine}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-[#176BCA] hover:underline"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add Line
                  </button>
                </div>

                <div className="overflow-x-auto border border-slate-200 rounded-xl">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                      <tr>
                        <th className="p-2.5">Product Description</th>
                        <th className="p-2.5 w-20">Qty</th>
                        <th className="p-2.5 w-28">Unit Price</th>
                        <th className="p-2.5 w-28">Prev Price</th>
                        <th className="p-2.5 w-28 text-right">Line Total</th>
                        <th className="p-2.5 w-10" />
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {items.map((it, idx) => (
                        <tr key={idx}>
                          <td className="p-2">
                            <input
                              type="text"
                              value={it.product_name}
                              onChange={(e) => handleItemChange(idx, 'product_name', e.target.value)}
                              className="w-full border border-slate-200 rounded px-2 py-1 text-xs"
                            />
                            {it.matched_product_name && (
                              <div className="text-[10px] text-[#008F83] mt-0.5">
                                Matched SKU: {it.matched_product_name}
                              </div>
                            )}
                          </td>
                          <td className="p-2">
                            <input
                              type="number"
                              min={1}
                              value={it.quantity}
                              onChange={(e) =>
                                handleItemChange(idx, 'quantity', Math.max(1, Number(e.target.value)))
                              }
                              className="w-full border border-slate-200 rounded px-2 py-1 text-xs"
                            />
                          </td>
                          <td className="p-2">
                            <input
                              type="number"
                              step="0.01"
                              value={it.unit_price}
                              onChange={(e) =>
                                handleItemChange(idx, 'unit_price', Number(e.target.value))
                              }
                              className="w-full border border-slate-200 rounded px-2 py-1 text-xs"
                            />
                          </td>
                          <td className="p-2 text-xs">
                            {it.previous_purchase_price ? (
                              <div>
                                <span>{formatINR(it.previous_purchase_price)}</span>
                                {it.price_change_pct !== null &&
                                  it.price_change_pct !== undefined &&
                                  Math.abs(it.price_change_pct) >= 3 && (
                                    <div
                                      className={`text-[10px] font-semibold ${
                                        it.price_change_pct > 0 ? 'text-red-600' : 'text-emerald-600'
                                      }`}
                                    >
                                      {it.price_change_pct > 0 ? '+' : ''}
                                      {it.price_change_pct}%
                                    </div>
                                  )}
                              </div>
                            ) : (
                              <span className="text-slate-400">New SKU</span>
                            )}
                          </td>
                          <td className="p-2 text-right font-semibold">
                            {formatINR(it.line_total)}
                          </td>
                          <td className="p-2 text-right">
                            <button
                              onClick={() => removeLine(idx)}
                              className="text-slate-400 hover:text-red-600"
                              aria-label="Remove line"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Totals + Action */}
              <div className="grid sm:grid-cols-3 gap-3 pt-1">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Subtotal (INR)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    value={subtotal}
                    onChange={(e) => setSubtotal(Number(e.target.value))}
                    className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Tax / GST (INR)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    value={taxAmount}
                    onChange={(e) => setTaxAmount(Number(e.target.value))}
                    className="w-full text-xs border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Document Total (INR)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    value={totalAmount}
                    onChange={(e) => setTotalAmount(Number(e.target.value))}
                    className={`w-full text-xs border rounded-lg px-3 py-2 font-bold ${
                      liveMathMismatch ? 'border-amber-400 bg-amber-50' : 'border-slate-300'
                    }`}
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-200">
                <div className="text-xs text-slate-500">
                  Computed total: <strong>{formatINR(computedExpectedTotal)}</strong>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setOcrResult(null)}
                    className="px-4 py-2 rounded-lg border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleConfirmSave}
                    disabled={saving || ocrResult.consistency_checks.is_duplicate}
                    className="px-5 py-2 rounded-lg bg-[#008F83] hover:bg-[#00746A] text-white text-xs font-semibold transition disabled:opacity-50"
                  >
                    {saving ? 'Updating Inventory...' : 'Confirm & Update Inventory'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Saved Invoice Ledger */}
      <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
        <h2 className="text-sm font-bold text-[#102A43] mb-3">Verified Distributor Invoice History</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 font-medium">Invoice No</th>
                <th className="py-2 font-medium">Distributor</th>
                <th className="py-2 font-medium">Date</th>
                <th className="py-2 font-medium text-right">Items</th>
                <th className="py-2 font-medium text-right">Total</th>
                <th className="py-2 font-medium">Source</th>
                <th className="py-2 font-medium text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {savedInvoices.slice(0, 15).map((inv) => (
                <tr key={inv.invoice_id} className="hover:bg-slate-50/70">
                  <td className="py-2.5 font-semibold text-[#102A43]">{inv.invoice_number}</td>
                  <td className="py-2.5 text-slate-700">{inv.distributor_name}</td>
                  <td className="py-2.5 text-slate-500">{inv.invoice_date}</td>
                  <td className="py-2.5 text-right">{inv.item_count}</td>
                  <td className="py-2.5 text-right font-semibold">{formatINR(inv.total_amount)}</td>
                  <td className="py-2.5 text-slate-500">{inv.source}</td>
                  <td className="py-2.5 text-right">
                    <StatusBadge status={inv.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
