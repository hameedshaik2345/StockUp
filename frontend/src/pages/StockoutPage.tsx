import React, { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { StockoutItem } from '../types';
import { ErrorBanner, SkeletonCard, StatusBadge } from '../components/UI';

export const StockoutPage: React.FC = () => {
  const { storeId } = useDemo();

  const [horizon, setHorizon] = useState<7 | 14 | 30>(14);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [data, setData] = useState<{
    model_label: string;
    summary_counts: Record<string, number>;
    items: StockoutItem[];
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadStockouts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get(`/stockouts/${storeId}`, {
        params: { horizon, status: statusFilter },
      });
      setData(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load stock-out predictions.');
    } finally {
      setLoading(false);
    }
  }, [storeId, horizon, statusFilter]);

  useEffect(() => {
    loadStockouts();
  }, [loadStockouts]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#102A43]">Stock-Out Depletion & Alerts</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Combines current stock with predicted demand ({data?.model_label || 'ML model'}) to
            estimate depletion dates and shortages.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 text-xs">
            {([7, 14, 30] as const).map((h) => (
              <button
                key={h}
                onClick={() => setHorizon(h)}
                className={`px-3 py-1.5 rounded-md font-semibold ${
                  horizon === h ? 'bg-[#102A43] text-white' : 'text-slate-600'
                }`}
              >
                {h}d Horizon
              </button>
            ))}
          </div>
          <button
            onClick={loadStockouts}
            className="p-2 rounded-lg bg-white border border-slate-200 text-slate-600 hover:bg-slate-50"
            title="Refresh predictions"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadStockouts} />}

      {loading && !data ? (
        <SkeletonCard className="h-72" />
      ) : (
        data && (
          <>
            {/* Status Filter Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
              {[
                { key: 'all', label: 'All SKUs', count: Object.values(data.summary_counts).reduce((a, b) => a + b, 0), ring: 'border-slate-200' },
                { key: 'Critical', label: 'Critical (≤3d)', count: data.summary_counts['Critical'] || 0, ring: 'border-red-200 bg-red-50/40 text-red-800' },
                { key: 'Low stock', label: 'Low Stock (4-7d)', count: data.summary_counts['Low stock'] || 0, ring: 'border-amber-200 bg-amber-50/40 text-amber-800' },
                { key: 'Healthy', label: 'Healthy', count: data.summary_counts['Healthy'] || 0, ring: 'border-emerald-200 bg-emerald-50/40 text-emerald-800' },
                { key: 'Overstocked', label: 'Overstocked (>35d)', count: data.summary_counts['Overstocked'] || 0, ring: 'border-blue-200 bg-blue-50/40 text-blue-800' },
              ].map((card) => (
                <button
                  key={card.key}
                  onClick={() => setStatusFilter(card.key)}
                  className={`p-4 rounded-xl border text-left transition ${card.ring} ${
                    statusFilter === card.key ? 'ring-2 ring-[#176BCA]' : 'bg-white'
                  }`}
                >
                  <div className="text-xs font-medium opacity-80">{card.label}</div>
                  <div className="text-2xl font-bold mt-1">{card.count}</div>
                </button>
              ))}
            </div>

            {/* Table */}
            <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                    <tr>
                      <th className="p-3 font-semibold">Product</th>
                      <th className="p-3 font-semibold text-right">Stock</th>
                      <th className="p-3 font-semibold text-right">{horizon}d Demand</th>
                      <th className="p-3 font-semibold text-right">Shortage</th>
                      <th className="p-3 font-semibold text-right">Coverage</th>
                      <th className="p-3 font-semibold">Est. Stock-Out</th>
                      <th className="p-3 font-semibold">Status</th>
                      <th className="p-3 font-semibold min-w-[280px]">Explanation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.items.map((item) => (
                      <tr key={item.product_id} className="hover:bg-slate-50/70 align-top">
                        <td className="p-3">
                          <div className="font-semibold text-[#102A43]">{item.product_name}</div>
                          <div className="text-[11px] text-slate-500">
                            {item.category} • {item.supplier}
                          </div>
                        </td>
                        <td className="p-3 text-right font-bold">{item.current_stock}</td>
                        <td className="p-3 text-right">{item.predicted_demand}</td>
                        <td className="p-3 text-right font-semibold text-red-600">
                          {item.expected_shortage > 0 ? item.expected_shortage : '—'}
                        </td>
                        <td className="p-3 text-right font-semibold">{item.coverage_days}d</td>
                        <td className="p-3 text-slate-600">
                          {item.estimated_stockout_date || 'Safe (>90d)'}
                        </td>
                        <td className="p-3">
                          <StatusBadge status={item.status} />
                        </td>
                        <td className="p-3 text-slate-600 leading-relaxed">{item.explanation}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {data.items.length === 0 && (
                <div className="p-8 text-center text-xs text-slate-500">
                  <AlertTriangle className="w-5 h-5 mx-auto mb-2 text-slate-400" />
                  No products match this status filter.
                </div>
              )}
            </div>
          </>
        )
      )}
    </div>
  );
};
