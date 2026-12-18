import React, { useEffect, useState } from 'react';
import { RotateCcw, Save, Store } from 'lucide-react';
import { api } from '../services/api';
import { useDemo } from '../context/DemoContext';

export const SettingsPage: React.FC = () => {
  const { storeId, setStoreId, stores, currentStore, refreshStores, addToast } = useDemo();

  const [merchantName, setMerchantName] = useState('');
  const [storeName, setStoreName] = useState('');
  const [location, setLocation] = useState('');
  const [phone, setPhone] = useState('');
  const [gstin, setGstin] = useState('');
  const [criticalDays, setCriticalDays] = useState(3);
  const [lowDays, setLowDays] = useState(7);
  const [overstockDays, setOverstockDays] = useState(35);
  const [expiryDays, setExpiryDays] = useState(21);
  const [saving, setSaving] = useState(false);
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    if (currentStore) {
      setMerchantName(currentStore.merchant_name);
      setStoreName(currentStore.store_name);
      setLocation(currentStore.location);
      setPhone(currentStore.phone);
      setGstin(currentStore.gstin);
      setCriticalDays(currentStore.critical_stock_days);
      setLowDays(currentStore.low_stock_days);
      setOverstockDays(currentStore.overstock_days);
      setExpiryDays(currentStore.expiry_alert_days);
    }
  }, [currentStore]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.patch(`/stores/${storeId}/settings`, {
        merchant_name: merchantName,
        store_name: storeName,
        location,
        phone,
        gstin,
        critical_stock_days: criticalDays,
        low_stock_days: lowDays,
        overstock_days: overstockDays,
        expiry_alert_days: expiryDays,
      });
      await refreshStores();
      addToast('success', 'Store profile & alert thresholds saved.');
    } catch (err: any) {
      addToast('error', err?.response?.data?.detail || 'Failed to save settings.');
    } finally {
      setSaving(false);
    }
  };

  const handleResetDemo = async () => {
    setResetting(true);
    try {
      await api.post('/demo/reset');
      setStoreId('STR-001');
      await refreshStores();
      addToast('success', 'Demo database reset to clean synthetic baseline.');
    } catch {
      addToast('error', 'Failed to reset demo dataset.');
    } finally {
      setResetting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-[#102A43]">Settings & Demo Controls</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Manage synthetic merchant profile, inventory alert thresholds, currency (INR), and demo
          dataset state.
        </p>
      </div>

      {/* Store Switcher */}
      <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm">
        <div className="flex items-center gap-2 text-sm font-bold text-[#102A43] mb-3">
          <Store className="w-4 h-4 text-[#008F83]" /> Switch Seeded Demo Store
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {stores.map((s) => (
            <button
              key={s.store_id}
              onClick={() => setStoreId(s.store_id)}
              className={`p-3.5 rounded-xl border text-left transition ${
                s.store_id === storeId
                  ? 'border-[#176BCA] bg-blue-50/50 ring-1 ring-[#176BCA]'
                  : 'border-slate-200 hover:bg-slate-50'
              }`}
            >
              <div className="text-xs font-bold text-[#102A43]">{s.store_name}</div>
              <div className="text-[11px] text-slate-500 mt-0.5">{s.merchant_name}</div>
              <div className="text-[11px] text-slate-400 mt-0.5">{s.location}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Profile & Alert Preferences */}
      <form
        onSubmit={handleSave}
        className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm space-y-5"
      >
        <h2 className="text-sm font-bold text-[#102A43]">Merchant Profile & Alert Preferences</h2>
        <div className="grid sm:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-600 mb-1">Merchant Name</label>
            <input
              type="text"
              value={merchantName}
              onChange={(e) => setMerchantName(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">Store Name</label>
            <input
              type="text"
              value={storeName}
              onChange={(e) => setStoreName(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">Business Location</label>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">Currency</label>
            <input
              type="text"
              value="INR (₹) — Indian Rupee"
              disabled
              className="w-full border border-slate-200 bg-slate-50 rounded-lg px-3 py-2 text-slate-500"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">
              Critical Shortage Threshold (Days)
            </label>
            <input
              type="number"
              min={1}
              max={14}
              value={criticalDays}
              onChange={(e) => setCriticalDays(Number(e.target.value))}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">
              Low Stock Threshold (Days)
            </label>
            <input
              type="number"
              min={2}
              max={30}
              value={lowDays}
              onChange={(e) => setLowDays(Number(e.target.value))}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">
              Overstocked Threshold (Days)
            </label>
            <input
              type="number"
              min={15}
              max={120}
              value={overstockDays}
              onChange={(e) => setOverstockDays(Number(e.target.value))}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">
              Expiry Alert Window (Days)
            </label>
            <input
              type="number"
              min={3}
              max={90}
              value={expiryDays}
              onChange={(e) => setExpiryDays(Number(e.target.value))}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2 rounded-lg bg-[#176BCA] hover:bg-[#1359A8] text-white text-xs font-semibold transition disabled:opacity-60"
          >
            <Save className="w-4 h-4" />
            {saving ? 'Saving...' : 'Save Preferences'}
          </button>
        </div>
      </form>

      {/* Demo Controls */}
      <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-bold text-[#102A43]">Reset & Reload Synthetic Dataset</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Restore all 5 synthetic kirana stores, 105+ products, 12-month sales logs, and initial
            invoices back to the clean seeded demo state.
          </p>
        </div>
        <button
          onClick={handleResetDemo}
          disabled={resetting}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#102A43] hover:bg-[#1D3B58] text-white text-xs font-semibold shrink-0 transition disabled:opacity-60"
        >
          <RotateCcw className={`w-4 h-4 ${resetting ? 'animate-spin' : ''}`} />
          {resetting ? 'Reloading Dataset...' : 'Reset Demo Data'}
        </button>
      </div>
    </div>
  );
};
