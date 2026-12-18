import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  BarChart,
  Bar,
} from 'recharts';
import { TrendingUp, Info, Cpu, AlertCircle, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { ForecastResponse, ProductItem } from '../types';
import { ErrorBanner, SkeletonCard } from '../components/UI';

export const ForecastingPage: React.FC = () => {
  const { storeId } = useDemo();

  const [products, setProducts] = useState<ProductItem[]>([]);
  const [selectedProductId, setSelectedProductId] = useState<string>('');
  const [horizon, setHorizon] = useState<7 | 14 | 30>(14);
  const [modelChoice, setModelChoice] = useState<'best' | 'xgboost' | 'random_forest' | 'moving_average'>('best');

  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<ProductItem[]>(`/products/${storeId}`).then((res) => {
      setProducts(res.data);
      if (res.data.length > 0) {
        const preferred =
          res.data.find((p) => p.product_name.includes('Fortune Sunlite')) || res.data[0];
        setSelectedProductId(preferred.product_id);
      }
    });
  }, [storeId]);

  const loadForecast = useCallback(async () => {
    if (!selectedProductId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<ForecastResponse>(
        `/forecast/${storeId}/${selectedProductId}`,
        { params: { horizon, model: modelChoice } }
      );
      setForecast(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to run demand forecast.');
    } finally {
      setLoading(false);
    }
  }, [storeId, selectedProductId, horizon, modelChoice]);

  useEffect(() => {
    loadForecast();
  }, [loadForecast]);

  const combinedSeries = useMemo(() => {
    if (!forecast) return [];
    const hist = forecast.historical_series.slice(-30).map((h) => ({
      date: h.date,
      historical: h.units_sold,
      predicted: null as number | null,
      baseline_ma: null as number | null,
      band: null as [number, number] | null,
    }));
    const fut = forecast.forecast_series.map((f) => ({
      date: f.date,
      historical: null as number | null,
      predicted: f.predicted_units,
      baseline_ma: f.baseline_ma,
      band: [f.lower_bound, f.upper_bound] as [number, number],
    }));
    return [...hist, ...fut];
  }, [forecast]);

  const featureData = useMemo(() => {
    if (!forecast) return [];
    return Object.entries(forecast.feature_importances)
      .slice(0, 8)
      .map(([name, val]) => ({
        feature: name.replace(/_/g, ' '),
        importance: Number((val * 100).toFixed(1)),
      }));
  }, [forecast]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#102A43]">AI Demand Forecasting</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Real chronological ML inference using Scikit-learn Random Forest, XGBoost, and Moving
            Average baseline — evaluated without future leakage.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={selectedProductId}
            onChange={(e) => setSelectedProductId(e.target.value)}
            aria-label="Select product to forecast"
            className="text-xs font-medium bg-white border border-slate-200 rounded-lg px-3 py-2 text-[#102A43] max-w-xs"
          >
            {products.map((p) => (
              <option key={p.product_id} value={p.product_id}>
                {p.product_name} ({p.category})
              </option>
            ))}
          </select>

          <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 text-xs">
            {([7, 14, 30] as const).map((h) => (
              <button
                key={h}
                onClick={() => setHorizon(h)}
                className={`px-3 py-1.5 rounded-md font-semibold transition ${
                  horizon === h ? 'bg-[#102A43] text-white' : 'text-slate-600 hover:bg-slate-50'
                }`}
              >
                {h} Days
              </button>
            ))}
          </div>

          <select
            value={modelChoice}
            onChange={(e) => setModelChoice(e.target.value as any)}
            aria-label="Select forecasting model"
            className="text-xs font-medium bg-white border border-slate-200 rounded-lg px-3 py-2 text-[#102A43]"
          >
            <option value="best">Auto-Selected Best Model</option>
            <option value="xgboost">XGBoost Regressor</option>
            <option value="random_forest">Random Forest Regressor</option>
            <option value="moving_average">Moving Average Baseline</option>
          </select>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadForecast} />}

      {loading && !forecast ? (
        <div className="space-y-4">
          <SkeletonCard className="h-32" />
          <SkeletonCard className="h-80" />
        </div>
      ) : (
        forecast && (
          <>
            {forecast.is_fallback && (
              <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex items-start gap-3 text-xs text-amber-900">
                <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                <div>
                  <strong>Cold-Start Fallback Active:</strong> This product has{' '}
                  {forecast.history_days_count} days of sales history (below the 14-day minimum
                  required for lag features). Using category-calibrated baseline heuristics.
                </div>
              </div>
            )}

            {/* Forecast Summary KPIs */}
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
                <div className="text-xs text-slate-500 font-medium">
                  Predicted {forecast.horizon_days}-Day Demand
                </div>
                <div className="text-2xl font-bold text-[#102A43] mt-1">
                  {forecast.summary.total_predicted_units} units
                </div>
                <div className="text-[11px] text-[#008F83] font-medium mt-1">
                  ~{forecast.summary.avg_predicted_daily} units/day projected
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
                <div className="text-xs text-slate-500 font-medium">Recent 7d vs 30d Average</div>
                <div className="text-2xl font-bold text-[#102A43] mt-1">
                  {forecast.summary.recent_7d_avg} / day
                </div>
                <div className="text-[11px] text-slate-500 mt-1">
                  30d baseline: {forecast.summary.recent_30d_avg}/day (
                  {forecast.summary.trend_vs_30d_pct >= 0 ? '+' : ''}
                  {forecast.summary.trend_vs_30d_pct}%)
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
                <div className="text-xs text-slate-500 font-medium">Active Inference Model</div>
                <div className="text-base font-bold text-[#176BCA] mt-1.5">
                  {forecast.model_label}
                </div>
                <div className="text-[11px] text-slate-500 mt-1">
                  Best validated: {forecast.selected_best_model.toUpperCase()}
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
                <div className="text-xs text-slate-500 font-medium">Historical Depth</div>
                <div className="text-2xl font-bold text-[#102A43] mt-1">
                  {forecast.history_days_count} days
                </div>
                <div className="text-[11px] text-emerald-600 font-medium mt-1">
                  Chronological train/val/test
                </div>
              </div>
            </div>

            {/* Historical + Forecasted Chart */}
            <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <div>
                  <h2 className="text-sm font-bold text-[#102A43]">
                    Historical Demand (30d) & Next {forecast.horizon_days}-Day ML Forecast —{' '}
                    {forecast.product_name}
                  </h2>
                  <p className="text-xs text-slate-500">
                    Compares recursive ML forecast (with uncertainty band) against Moving Average
                    baseline
                  </p>
                </div>
                <TrendingUp className="w-4 h-4 text-[#176BCA]" />
              </div>

              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={combinedSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748B' }} minTickGap={16} />
                    <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Area
                      type="monotone"
                      dataKey="band"
                      name="Prediction Band"
                      stroke="none"
                      fill="#008F83"
                      fillOpacity={0.14}
                    />
                    <Line
                      type="monotone"
                      dataKey="historical"
                      name="Historical Units Sold"
                      stroke="#102A43"
                      strokeWidth={2}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="predicted"
                      name="ML Forecasted Units"
                      stroke="#008F83"
                      strokeWidth={2.5}
                      dot={{ r: 2.5 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="baseline_ma"
                      name="Moving Avg Baseline"
                      stroke="#94A3B8"
                      strokeDasharray="4 4"
                      strokeWidth={1.8}
                      dot={false}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Actual vs Predicted & Feature Importances */}
            <div className="grid lg:grid-cols-12 gap-6">
              <div className="lg:col-span-7 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
                <h2 className="text-sm font-bold text-[#102A43]">
                  Actual vs Predicted Sales (Held-Out Test Window)
                </h2>
                <p className="text-xs text-slate-500 mb-4">
                  Unseen chronological test set performance for {forecast.product_name}
                </p>
                {forecast.actual_vs_predicted.length === 0 ? (
                  <p className="text-xs text-slate-500 py-12 text-center">
                    Held-out test evaluation series unavailable for newly added products.
                  </p>
                ) : (
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <ComposedChart data={forecast.actual_vs_predicted}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#64748B' }} minTickGap={16} />
                        <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                        <Tooltip />
                        <Legend wrapperStyle={{ fontSize: 12 }} />
                        <Line
                          type="monotone"
                          dataKey="actual"
                          name="Actual Sales"
                          stroke="#102A43"
                          strokeWidth={2}
                          dot={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="predicted"
                          name="Model Predicted"
                          stroke="#176BCA"
                          strokeWidth={2}
                          dot={false}
                        />
                      </ComposedChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>

              <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
                <h2 className="text-sm font-bold text-[#102A43]">Top Predictive Features</h2>
                <p className="text-xs text-slate-500 mb-4">
                  Relative feature importance (%) in selected tree model
                </p>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={featureData} layout="vertical" margin={{ left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} unit="%" />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        tick={{ fontSize: 11, fill: '#102A43' }}
                        width={110}
                      />
                      <Tooltip formatter={(v: number) => `${v}%`} />
                      <Bar dataKey="importance" fill="#176BCA" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Model Comparison Table */}
            <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <Cpu className="w-4 h-4 text-[#008F83]" />
                <h2 className="text-sm font-bold text-[#102A43]">
                  Model Benchmark Comparison (Chronological Validation & Test Splits)
                </h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                    <tr>
                      <th className="p-3 font-semibold">Model</th>
                      <th className="p-3 font-semibold text-right">Val MAE</th>
                      <th className="p-3 font-semibold text-right">Val RMSE</th>
                      <th className="p-3 font-semibold text-right">Val WAPE</th>
                      <th className="p-3 font-semibold text-right">Test MAE</th>
                      <th className="p-3 font-semibold text-right">Test RMSE</th>
                      <th className="p-3 font-semibold text-right">Test WAPE</th>
                      <th className="p-3 font-semibold text-right">Selection</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {Object.entries(forecast.model_comparison).map(([k, m]) => {
                      const isBest = k === forecast.selected_best_model;
                      return (
                        <tr key={k} className={isBest ? 'bg-teal-50/40' : ''}>
                          <td className="p-3 font-semibold text-[#102A43]">{m.label}</td>
                          <td className="p-3 text-right">{m.validation.mae}</td>
                          <td className="p-3 text-right">{m.validation.rmse}</td>
                          <td className="p-3 text-right font-semibold">{m.validation.wape}%</td>
                          <td className="p-3 text-right">{m.test.mae}</td>
                          <td className="p-3 text-right">{m.test.rmse}</td>
                          <td className="p-3 text-right font-semibold">{m.test.wape}%</td>
                          <td className="p-3 text-right">
                            {isBest ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
                                <CheckCircle2 className="w-3.5 h-3.5" /> Selected
                              </span>
                            ) : (
                              <span className="text-slate-400">Benchmarked</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Explanation & Limitations */}
            <div className="grid lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
                <h3 className="text-sm font-bold text-[#102A43] mb-2">
                  Forecast Explanation (Grounded in Model & Sales Data)
                </h3>
                <p className="text-xs text-slate-700 leading-relaxed">{forecast.explanation}</p>
              </div>
              <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
                <h3 className="text-sm font-bold text-[#102A43] mb-2 flex items-center gap-1.5">
                  <Info className="w-4 h-4 text-[#176BCA]" /> Prediction Limitations
                </h3>
                <ul className="space-y-1.5 text-xs text-slate-600 list-disc pl-4">
                  {forecast.limitations.map((lim, idx) => (
                    <li key={idx}>{lim}</li>
                  ))}
                </ul>
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
};
