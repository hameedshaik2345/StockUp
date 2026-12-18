import React, { useCallback, useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { api, API_BASE_URL } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { ErrorBanner, SkeletonCard } from '../components/UI';

const REPORT_TYPES = [
  { id: 'inventory', label: 'Inventory Health Report', desc: 'Current stock, valuation, coverage & status' },
  { id: 'demand', label: 'Product Demand Report', desc: '14-day projected demand & shortage risks' },
  { id: 'sales', label: 'Sales Performance Report', desc: 'Cumulative product revenue & units sold' },
  { id: 'invoices', label: 'Invoice History Report', desc: 'Distributor bills, tax & verification ledger' },
  { id: 'suppliers', label: 'Supplier Comparison Report', desc: 'Spend, lead times & active SKUs per distributor' },
  { id: 'forecast-performance', label: 'ML Forecast Performance', desc: 'Validation & test MAE, RMSE, WAPE benchmarks' },
] as const;

export const ReportsPage: React.FC = () => {
  const { storeId } = useDemo();

  const [reportType, setReportType] = useState<string>('inventory');
  const [payload, setPayload] = useState<{
    title: string;
    headers: string[];
    rows: Array<Array<string | number>>;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPreview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get(`/reports/${storeId}/${reportType}/preview`);
      setPayload(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to generate report preview.');
    } finally {
      setLoading(false);
    }
  }, [storeId, reportType]);

  useEffect(() => {
    loadPreview();
  }, [loadPreview]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#102A43]">Reports & Analytics Export</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Preview database-backed merchant reports and download them as CSV or formatted PDF.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <a
            href={`${API_BASE_URL}/reports/${storeId}/${reportType}/download?format=csv`}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-[#102A43] hover:bg-slate-50 transition"
          >
            <FileSpreadsheet className="w-4 h-4 text-[#008F83]" /> Download CSV
          </a>
          <a
            href={`${API_BASE_URL}/reports/${storeId}/${reportType}/download?format=pdf`}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#176BCA] hover:bg-[#1359A8] text-white text-xs font-semibold transition"
          >
            <Download className="w-4 h-4" /> Download PDF
          </a>
        </div>
      </div>

      {/* Report Selector Grid */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {REPORT_TYPES.map((rt) => (
          <button
            key={rt.id}
            onClick={() => setReportType(rt.id)}
            className={`text-left p-4 rounded-xl border transition ${
              reportType === rt.id
                ? 'bg-[#102A43] text-white border-[#102A43] shadow-sm'
                : 'bg-white text-[#102A43] border-slate-200/80 hover:border-[#176BCA]/50'
            }`}
          >
            <div className="flex items-center gap-2 text-xs font-bold">
              <FileText className="w-4 h-4 shrink-0" />
              {rt.label}
            </div>
            <p
              className={`text-[11px] mt-1 ${
                reportType === rt.id ? 'text-slate-300' : 'text-slate-500'
              }`}
            >
              {rt.desc}
            </p>
          </button>
        ))}
      </div>

      {error && <ErrorBanner message={error} onRetry={loadPreview} />}

      {loading ? (
        <SkeletonCard className="h-72" />
      ) : (
        payload && (
          <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
              <h2 className="text-sm font-bold text-[#102A43]">{payload.title}</h2>
              <span className="text-xs text-slate-500">{payload.rows.length} rows</span>
            </div>
            <div className="overflow-x-auto max-h-[480px]">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 sticky top-0">
                  <tr>
                    {payload.headers.map((h) => (
                      <th key={h} className="p-3 font-semibold whitespace-nowrap">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {payload.rows.slice(0, 60).map((row, rIdx) => (
                    <tr key={rIdx} className="hover:bg-slate-50/70">
                      {row.map((cell, cIdx) => (
                        <td key={cIdx} className="p-3 whitespace-nowrap text-slate-700">
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )
      )}
    </div>
  );
};
