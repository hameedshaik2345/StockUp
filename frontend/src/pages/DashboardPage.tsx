import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Package,
  IndianRupee,
  ShoppingBag,
  AlertTriangle,
  Archive,
  Clock,
  Calendar,
  ArrowUpRight,
  FileText,
  Sparkles,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { api, formatINR, formatNumber } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { DashboardData } from '../types';
import { ErrorBanner, SkeletonCard, StatusBadge } from '../components/UI';

const CHART_COLORS = [
  '#176BCA',
  '#008F83',
  '#102A43',
  '#38BDF8',
  '#F59E0B',
  '#10B981',
  '#6366F1',
  '#EC4899',
  '#8B5CF6',
  '#64748B',
];

export const DashboardPage: React.FC = () => {
  const { storeId } = useDemo();
  const navigate = useNavigate();

  const [range, setRange] = useState<'7d' | '30d' | '90d' | 'custom'>('30d');
  const [customStart, setCustomStart] = useState('2026-11-01');
  const [customEnd, setCustomEnd] = useState('2026-12-17');
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [trendMode, setTrendMode] = useState<'daily' | 'monthly'>('daily');

  const fetchDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = { range };
      if (range === 'custom') {
        params.start_date = customStart;
        params.end_date = customEnd;
      }
      const res = await api.get<DashboardData>(`/dashboard/${storeId}`, { params });
      setData(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load merchant dashboard metrics.');
    } finally {
      setLoading(false);
    }
  }, [storeId, range, customStart, customEnd]);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, idx) => (
            <SkeletonCard key={idx} />
          ))}
        </div>
        <div className="grid lg:grid-cols-2 gap-6">
          <SkeletonCard className="h-80" />
          <SkeletonCard className="h-80" />
        </div>
      </div>
    );
  }

  if (error) {
    return <ErrorBanner message={error} onRetry={fetchDashboard} />;
  }

  if (!data) return null;

  const { kpis } = data;

  return (
    <div className="space-y-6">
      {/* Header + Date Filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#102A43]">Merchant Intelligence Dashboard</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            {data.store.merchant_name} • {data.store.store_name} ({data.store.location}) • Showing{' '}
            <span className="font-medium text-slate-700">
              {data.date_filter.start_date} to {data.date_filter.end_date}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(['7d', '30d', '90d', 'custom'] as const).map((opt) => (
            <button
              key={opt}
              onClick={() => setRange(opt)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
                range === opt
                  ? 'bg-[#102A43] text-white border-[#102A43]'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {opt === '7d'
                ? 'Last 7 days'
                : opt === '30d'
                ? 'Last 30 days'
                : opt === '90d'
                ? 'Last 90 days'
                : 'Custom range'}
            </button>
          ))}
          {range === 'custom' && (
            <div className="flex items-center gap-1.5 bg-white border border-slate-200 rounded-lg px-2 py-1">
              <Calendar className="w-3.5 h-3.5 text-slate-400" />
              <input
                type="date"
                value={customStart}
                onChange={(e) => setCustomStart(e.target.value)}
                className="text-xs text-[#102A43] focus:outline-none"
              />
              <span className="text-xs text-slate-400">to</span>
              <input
                type="date"
                value={customEnd}
                onChange={(e) => setCustomEnd(e.target.value)}
                className="text-xs text-[#102A43] focus:outline-none"
              />
            </div>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
            <span>Total Products</span>
            <Package className="w-4 h-4 text-[#176BCA]" />
          </div>
          <div className="text-2xl font-bold text-[#102A43] mt-2">
            {formatNumber(kpis.total_products)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Active catalog SKUs</div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
            <span>Inventory Value</span>
            <IndianRupee className="w-4 h-4 text-[#008F83]" />
          </div>
          <div className="text-2xl font-bold text-[#102A43] mt-2">
            {formatINR(kpis.inventory_value)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">
            Retail: {formatINR(kpis.retail_value)}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
            <span>Total Sales</span>
            <ShoppingBag className="w-4 h-4 text-[#176BCA]" />
          </div>
          <div className="text-2xl font-bold text-[#102A43] mt-2">
            {formatINR(kpis.total_sales_revenue)}
          </div>
          <div className="text-[11px] text-emerald-600 font-medium mt-1">
            {formatNumber(kpis.total_units_sold)} units sold
          </div>
        </div>

        <div
          onClick={() => navigate('/stockouts')}
          className="bg-white rounded-xl border border-red-200/80 p-4 shadow-sm cursor-pointer hover:border-red-300 transition"
        >
          <div className="flex items-center justify-between text-xs text-red-700 font-medium">
            <span>Nearing Stock-Out</span>
            <AlertTriangle className="w-4 h-4 text-red-600" />
          </div>
          <div className="text-2xl font-bold text-red-700 mt-2">
            {kpis.nearing_stockout_count}
          </div>
          <div className="text-[11px] text-red-600 mt-1">
            {kpis.critical_stock_count} critical (≤3d)
          </div>
        </div>

        <div
          onClick={() => navigate('/stockouts')}
          className="bg-white rounded-xl border border-amber-200/80 p-4 shadow-sm cursor-pointer hover:border-amber-300 transition"
        >
          <div className="flex items-center justify-between text-xs text-amber-700 font-medium">
            <span>Overstocked SKUs</span>
            <Archive className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-amber-700 mt-2">
            {kpis.overstocked_count}
          </div>
          <div className="text-[11px] text-amber-700 mt-1">Excess &gt;35d stock</div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
            <span>Expiry Alerts</span>
            <Clock className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-[#102A43] mt-2">
            {kpis.upcoming_expiry_count}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Within alert window</div>
        </div>
      </div>

      {/* Charts Row 1 */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 min-w-0 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div>
              <h2 className="text-sm font-bold text-[#102A43]">Sales Revenue Trend</h2>
              <p className="text-xs text-slate-500">
                Computed directly from stored daily product transactions
              </p>
            </div>
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs">
              <button
                onClick={() => setTrendMode('daily')}
                className={`px-3 py-1 rounded-md font-medium transition ${
                  trendMode === 'daily' ? 'bg-white text-[#102A43] shadow-sm' : 'text-slate-500'
                }`}
              >
                Selected Period
              </button>
              <button
                onClick={() => setTrendMode('monthly')}
                className={`px-3 py-1 rounded-md font-medium transition ${
                  trendMode === 'monthly' ? 'bg-white text-[#102A43] shadow-sm' : 'text-slate-500'
                }`}
              >
                12-Month View
              </button>
            </div>
          </div>

          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              {trendMode === 'daily' ? (
                <AreaChart data={data.daily_sales_trend}>
                  <defs>
                    <linearGradient id="revFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#176BCA" stopOpacity={0.22} />
                      <stop offset="95%" stopColor="#176BCA" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748B' }} minTickGap={24} />
                  <YAxis
                    tick={{ fontSize: 11, fill: '#64748B' }}
                    tickFormatter={(v) => `₹${Math.round(v / 1000)}k`}
                  />
                  <Tooltip
                    formatter={(value: number) => [formatINR(value), 'Revenue']}
                    labelStyle={{ color: '#102A43', fontWeight: 600 }}
                  />
                  <Area
                    type="monotone"
                    dataKey="revenue"
                    stroke="#176BCA"
                    strokeWidth={2}
                    fill="url(#revFill)"
                  />
                </AreaChart>
              ) : (
                <BarChart data={data.monthly_sales_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748B' }} />
                  <YAxis
                    tick={{ fontSize: 11, fill: '#64748B' }}
                    tickFormatter={(v) => `₹${Math.round(v / 100000)}L`}
                  />
                  <Tooltip formatter={(value: number) => [formatINR(value), 'Monthly Revenue']} />
                  <Bar dataKey="revenue" fill="#008F83" radius={[4, 4, 0, 0]} />
                </BarChart>
              )}
            </ResponsiveContainer>
          </div>
        </div>

        {/* Inventory Distribution */}
        <div className="lg:col-span-4 min-w-0 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm flex flex-col">
          <h2 className="text-sm font-bold text-[#102A43]">Inventory Value by Category</h2>
          <p className="text-xs text-slate-500 mb-2">Current stock valuation distribution</p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.inventory_distribution}
                  dataKey="value"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={2}
                >
                  {data.inventory_distribution.map((_, idx) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(value: number) => formatINR(value)} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 space-y-1.5 overflow-y-auto max-h-32 pr-1">
            {data.inventory_distribution.slice(0, 6).map((cat, idx) => (
              <div key={cat.category} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 truncate">
                  <span
                    className="w-2.5 h-2.5 rounded-full shrink-0"
                    style={{ backgroundColor: CHART_COLORS[idx % CHART_COLORS.length] }}
                  />
                  <span className="truncate text-slate-700">{cat.category}</span>
                </div>
                <span className="font-semibold text-[#102A43]">{formatINR(cat.value)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Middle Row: Top Selling + AI Insights */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 min-w-0 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-[#102A43]">Top-Selling Products</h2>
              <p className="text-xs text-slate-500">By revenue in selected date range</p>
            </div>
            <button
              onClick={() => navigate('/forecasting')}
              className="text-xs font-semibold text-[#176BCA] hover:underline inline-flex items-center gap-1"
            >
              Forecast Demand <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2 font-medium">Product</th>
                  <th className="py-2 font-medium">Category</th>
                  <th className="py-2 font-medium text-right">Units</th>
                  <th className="py-2 font-medium text-right">Revenue</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.top_selling_products.map((p) => (
                  <tr key={p.product_id} className="hover:bg-slate-50/70">
                    <td className="py-2.5 font-medium text-[#102A43]">{p.product_name}</td>
                    <td className="py-2.5 text-slate-500">{p.category}</td>
                    <td className="py-2.5 text-right font-medium">{formatNumber(p.units_sold)}</td>
                    <td className="py-2.5 text-right font-semibold text-[#102A43]">
                      {formatINR(p.revenue)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* AI Insights */}
        <div className="lg:col-span-6 min-w-0 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-[#008F83]" />
              <h2 className="text-sm font-bold text-[#102A43]">AI-Generated Business Insights</h2>
            </div>
            <button
              onClick={() => navigate('/insights')}
              className="text-xs font-semibold text-[#176BCA] hover:underline inline-flex items-center gap-1"
            >
              Ask Questions <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="space-y-3">
            {data.ai_insights.map((ins) => {
              const badgeColor =
                ins.severity === 'critical'
                  ? 'bg-red-50 text-red-700 border-red-200'
                  : ins.severity === 'warning'
                  ? 'bg-amber-50 text-amber-700 border-amber-200'
                  : ins.severity === 'positive'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-blue-50 text-[#176BCA] border-blue-200';
              return (
                <div
                  key={ins.id}
                  className="p-3.5 rounded-xl bg-[#F6F8FC] border border-slate-200/70 flex items-start justify-between gap-3"
                >
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                      {ins.type}
                    </div>
                    <div className="text-xs font-bold text-[#102A43] mt-0.5">{ins.title}</div>
                    <p className="text-xs text-slate-600 mt-1 leading-relaxed">{ins.detail}</p>
                  </div>
                  <span className={`px-2.5 py-1 rounded-lg text-xs font-bold border shrink-0 ${badgeColor}`}>
                    {ins.metric}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Bottom Row: Expiry Alerts & Recent Invoices */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 min-w-0 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
          <h2 className="text-sm font-bold text-[#102A43] mb-3">Upcoming Expiry Alerts</h2>
          {data.expiry_alerts.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No products expiring within your store alert threshold.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 font-medium">Product</th>
                    <th className="py-2 font-medium text-right">Stock</th>
                    <th className="py-2 font-medium text-right">Expiry Date</th>
                    <th className="py-2 font-medium text-right">Days Left</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.expiry_alerts.map((e) => (
                    <tr key={e.product_id}>
                      <td className="py-2.5 font-medium text-[#102A43]">{e.product_name}</td>
                      <td className="py-2.5 text-right">{e.available_units}</td>
                      <td className="py-2.5 text-right text-slate-600">{e.expiry_date}</td>
                      <td className="py-2.5 text-right">
                        <span
                          className={`px-2 py-0.5 rounded-full font-semibold ${
                            e.days_remaining <= 7
                              ? 'bg-red-50 text-red-700'
                              : 'bg-amber-50 text-amber-700'
                          }`}
                        >
                          {e.days_remaining}d
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="lg:col-span-6 min-w-0 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-[#102A43]">Recent Distributor Invoices</h2>
            <button
              onClick={() => navigate('/invoices')}
              className="text-xs font-semibold text-[#176BCA] hover:underline inline-flex items-center gap-1"
            >
              Upload Invoice <FileText className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2 font-medium">Invoice No</th>
                  <th className="py-2 font-medium">Distributor</th>
                  <th className="py-2 font-medium">Date</th>
                  <th className="py-2 font-medium text-right">Total</th>
                  <th className="py-2 font-medium text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_invoices.map((inv) => (
                  <tr key={inv.invoice_id}>
                    <td className="py-2.5 font-medium text-[#102A43]">{inv.invoice_number}</td>
                    <td className="py-2.5 text-slate-600 truncate max-w-[160px]">
                      {inv.distributor_name}
                    </td>
                    <td className="py-2.5 text-slate-500">{inv.invoice_date}</td>
                    <td className="py-2.5 text-right font-semibold">{formatINR(inv.total_amount)}</td>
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
    </div>
  );
};
