import React, { useCallback, useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { Sliders, FlaskConical } from 'lucide-react';
import { api } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { ProductItem } from '../types';
import { ErrorBanner } from '../components/UI';

export const SimulatorPage: React.FC = () => {
  const { storeId } = useDemo();

  const [products, setProducts] = useState<ProductItem[]>([]);
  const [selectedProductId, setSelectedProductId] = useState('');
  const [horizonDays, setHorizonDays] = useState<14 | 30>(14);
  const [demandIncreasePct, setDemandIncreasePct] = useState(25);
  const [deliveryDelayDays, setDeliveryDelayDays] = useState(3);
  const [seasonalMultiplier, setSeasonalMultiplier] = useState(1.15);
  const [inventoryOverride, setInventoryOverride] = useState<number>(30);
  const [replenishmentQty, setReplenishmentQty] = useState<number>(40);

  const [simResult, setSimResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<ProductItem[]>(`/products/${storeId}`).then((res) => {
      setProducts(res.data);
      if (res.data.length > 0) {
        const chosen =
          res.data.find((p) => p.product_name.includes('Fortune Sunlite')) || res.data[0];
        setSelectedProductId(chosen.product_id);
        setInventoryOverride(chosen.available_units);
      }
    });
  }, [storeId]);

  const handleProductChange = (pid: string) => {
    setSelectedProductId(pid);
    const p = products.find((x) => x.product_id === pid);
    if (p) setInventoryOverride(p.available_units);
  };

  const runSimulation = useCallback(async () => {
    if (!selectedProductId) return;
    setError(null);
    try {
      const res = await api.post('/simulator/what-if', {
        store_id: storeId,
        product_id: selectedProductId,
        horizon_days: horizonDays,
        demand_increase_pct: demandIncreasePct,
        delivery_delay_days: deliveryDelayDays,
        existing_inventory_override: inventoryOverride,
        seasonal_multiplier: seasonalMultiplier,
        replenishment_qty: replenishmentQty,
        normal_lead_time_days: 2,
      });
      setSimResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Simulation failed.');
    }
  }, [
    storeId,
    selectedProductId,
    horizonDays,
    demandIncreasePct,
    deliveryDelayDays,
    inventoryOverride,
    seasonalMultiplier,
    replenishmentQty,
  ]);

  useEffect(() => {
    runSimulation();
  }, [runSimulation]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#102A43]">What-If Inventory Scenario Simulator</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Stress-test supplier delays, festive surges, and starting stock levels against your
            baseline ML forecast.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-800 text-xs font-semibold">
          <FlaskConical className="w-3.5 h-3.5" />
          Hypothetical Simulation (Separate from ML Baseline)
        </span>
      </div>

      {error && <ErrorBanner message={error} onRetry={runSimulation} />}

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Controls */}
        <div className="lg:col-span-4 bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#102A43]">
            <Sliders className="w-4 h-4 text-[#176BCA]" /> Scenario Parameters
          </div>

          <div className="space-y-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Product</label>
              <select
                value={selectedProductId}
                onChange={(e) => handleProductChange(e.target.value)}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 bg-white"
              >
                {products.map((p) => (
                  <option key={p.product_id} value={p.product_id}>
                    {p.product_name} (Stock: {p.available_units})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-600 mb-1">Simulation Horizon</label>
              <div className="inline-flex rounded-lg border border-slate-200 p-0.5 w-full">
                {([14, 30] as const).map((h) => (
                  <button
                    key={h}
                    type="button"
                    onClick={() => setHorizonDays(h)}
                    className={`flex-1 py-1.5 rounded-md font-semibold ${
                      horizonDays === h ? 'bg-[#102A43] text-white' : 'text-slate-600'
                    }`}
                  >
                    {h} Days
                  </button>
                ))}
              </div>
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-600 mb-1">
                <span>Expected Demand Increase</span>
                <span className="text-[#176BCA]">
                  {demandIncreasePct >= 0 ? `+${demandIncreasePct}%` : `${demandIncreasePct}%`}
                </span>
              </div>
              <input
                type="range"
                min={-30}
                max={150}
                step={5}
                value={demandIncreasePct}
                onChange={(e) => setDemandIncreasePct(Number(e.target.value))}
                className="w-full accent-[#176BCA]"
              />
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-600 mb-1">
                <span>Supplier Delivery Delay</span>
                <span className="text-amber-700">+{deliveryDelayDays} days</span>
              </div>
              <input
                type="range"
                min={0}
                max={14}
                step={1}
                value={deliveryDelayDays}
                onChange={(e) => setDeliveryDelayDays(Number(e.target.value))}
                className="w-full accent-amber-600"
              />
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-600 mb-1">
                <span>Seasonal Sales Multiplier</span>
                <span className="text-[#008F83]">{seasonalMultiplier.toFixed(2)}x</span>
              </div>
              <input
                type="range"
                min={0.6}
                max={2.0}
                step={0.05}
                value={seasonalMultiplier}
                onChange={(e) => setSeasonalMultiplier(Number(e.target.value))}
                className="w-full accent-[#008F83]"
              />
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <label className="block font-semibold text-slate-600 mb-1">
                  Simulated Start Stock
                </label>
                <input
                  type="number"
                  min={0}
                  value={inventoryOverride}
                  onChange={(e) => setInventoryOverride(Math.max(0, Number(e.target.value)))}
                  className="w-full border border-slate-300 rounded-lg px-3 py-1.5"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">
                  Pending Reorder Qty
                </label>
                <input
                  type="number"
                  min={0}
                  value={replenishmentQty}
                  onChange={(e) => setReplenishmentQty(Math.max(0, Number(e.target.value)))}
                  className="w-full border border-slate-300 rounded-lg px-3 py-1.5"
                />
              </div>
            </div>
          </div>
        </div>

        {/* Comparison Results */}
        <div className="lg:col-span-8 space-y-5">
          {simResult && (
            <>
              <div className="grid sm:grid-cols-2 gap-4">
                <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">
                    Baseline ML Forecast
                  </div>
                  <div className="grid grid-cols-2 gap-3 mt-3 text-xs">
                    <div>
                      <div className="text-slate-500">Predicted Demand</div>
                      <div className="text-lg font-bold text-[#102A43]">
                        {simResult.baseline.predicted_demand} units
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Coverage</div>
                      <div className="text-lg font-bold text-[#176BCA]">
                        {simResult.baseline.coverage_days} days
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Est. Stock-Out</div>
                      <div className="font-semibold text-[#102A43]">
                        {simResult.baseline.stockout_date || 'No stock-out'}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Expected Shortage</div>
                      <div className="font-semibold text-[#102A43]">
                        {simResult.baseline.expected_shortage} units
                      </div>
                    </div>
                  </div>
                </div>

                <div className="bg-white rounded-xl border border-amber-300 p-4 shadow-sm">
                  <div className="text-xs font-bold uppercase tracking-wide text-amber-800">
                    Hypothetical Scenario Output
                  </div>
                  <div className="grid grid-cols-2 gap-3 mt-3 text-xs">
                    <div>
                      <div className="text-slate-500">Simulated Demand</div>
                      <div className="text-lg font-bold text-[#102A43]">
                        {simResult.simulated.predicted_demand} units
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Simulated Coverage</div>
                      <div className="text-lg font-bold text-amber-700">
                        {simResult.simulated.coverage_days} days
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Est. Stock-Out</div>
                      <div className="font-semibold text-red-600">
                        {simResult.simulated.stockout_date || 'No stock-out'}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Simulated Shortage</div>
                      <div className="font-semibold text-red-600">
                        {simResult.simulated.expected_shortage} units
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
                <h2 className="text-sm font-bold text-[#102A43]">
                  Projected Available Inventory: Baseline vs Simulated Scenario
                </h2>
                <p className="text-xs text-slate-500 mb-4">
                  Tracks daily remaining units including pending replenishment arrival (day 2 +
                  delay)
                </p>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={simResult.timeline}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748B' }} minTickGap={16} />
                      <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Area
                        type="monotone"
                        dataKey="baseline_stock"
                        name="Baseline Stock (ML)"
                        stroke="#176BCA"
                        fill="#176BCA"
                        fillOpacity={0.14}
                        strokeWidth={2}
                      />
                      <Area
                        type="monotone"
                        dataKey="simulated_stock"
                        name="Simulated Stock (What-If)"
                        stroke="#D97706"
                        fill="#F59E0B"
                        fillOpacity={0.15}
                        strokeWidth={2.2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
