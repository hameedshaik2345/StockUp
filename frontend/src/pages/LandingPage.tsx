import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  FileScan,
  AlertTriangle,
  TrendingUp,
  Sliders,
  Sparkles,
  CheckCircle2,
  Github,
  Layers,
  ShieldCheck,
} from 'lucide-react';
import { StockUpLogo } from '../components/Logo';
import { api, GITHUB_REPO_URL } from '../services/api';
import { useDemo } from '../context/DemoContext';

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { setStoreId, addToast } = useDemo();
  const [launching, setLaunching] = useState(false);

  const handleLaunchDemo = async () => {
    setLaunching(true);
    try {
      const res = await api.post('/demo/launch');
      setStoreId(res.data.store_id || 'STR-001');
      addToast('success', `Opened demo store: ${res.data.store_name}`);
      navigate('/dashboard');
    } catch {
      setStoreId('STR-001');
      navigate('/dashboard');
    } finally {
      setLaunching(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F8FC] text-[#102A43]">
      {/* Top Navbar */}
      <header className="bg-white/90 backdrop-blur border-b border-slate-200/80 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <StockUpLogo size={34} />
          <div className="flex items-center gap-3">
            <a
              href={GITHUB_REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-[#102A43] px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 transition"
            >
              <Github className="w-4 h-4" />
              <span className="hidden sm:inline">GitHub</span>
            </a>
            <button
              onClick={handleLaunchDemo}
              disabled={launching}
              className="inline-flex items-center gap-2 bg-[#176BCA] hover:bg-[#1359A8] text-white text-sm font-semibold px-4 py-2 rounded-lg shadow-sm transition disabled:opacity-60"
            >
              {launching ? 'Opening Demo...' : 'Launch Demo'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pt-12 pb-14">
        <div className="grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-50 border border-teal-200 text-[#008F83] text-xs font-semibold">
              <ShieldCheck className="w-3.5 h-3.5" />
              Independent Hackathon Prototype • Synthetic Merchant Dataset
            </div>

            <h1 className="text-3xl sm:text-4xl lg:text-[42px] font-bold tracking-tight text-[#102A43] leading-[1.18]">
              AI-Powered Inventory Intelligence for Indian Kirana Stores
            </h1>

            <p className="text-base text-slate-600 leading-relaxed max-w-xl">
              StockUp AI turns paper distributor invoices, daily sales logs, and seasonal demand
              signals into actionable restock decisions — helping micro-merchants prevent stock-outs,
              reduce expiry wastage, and protect working capital.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <button
                onClick={handleLaunchDemo}
                disabled={launching}
                className="inline-flex items-center gap-2 bg-[#176BCA] hover:bg-[#1359A8] text-white text-sm font-semibold px-6 py-3 rounded-xl shadow-sm transition"
              >
                {launching ? 'Loading Seeded Merchant...' : 'Launch Live Merchant Demo'}
                <ArrowRight className="w-4 h-4" />
              </button>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 bg-white hover:bg-slate-50 text-[#102A43] text-sm font-semibold px-5 py-3 rounded-xl border border-slate-200 transition"
              >
                How It Works
              </a>
            </div>

            <div className="grid grid-cols-3 gap-4 pt-4 border-t border-slate-200/80 max-w-lg">
              <div>
                <div className="text-lg font-bold text-[#102A43]">105+ SKUs</div>
                <div className="text-xs text-slate-500">10 kirana categories</div>
              </div>
              <div>
                <div className="text-lg font-bold text-[#008F83]">3 ML Models</div>
                <div className="text-xs text-slate-500">XGBoost, RF & MA</div>
              </div>
              <div>
                <div className="text-lg font-bold text-[#176BCA]">Local OCR</div>
                <div className="text-xs text-slate-500">JPG, PNG & PDF bills</div>
              </div>
            </div>
          </div>

          {/* Interactive Dashboard Preview Card */}
          <div className="lg:col-span-6">
            <div className="bg-white rounded-2xl border border-slate-200 shadow-md overflow-hidden">
              <div className="bg-[#102A43] px-5 py-3.5 flex items-center justify-between text-white">
                <div className="flex items-center gap-2.5">
                  <div className="w-2.5 h-2.5 rounded-full bg-emerald-400" />
                  <span className="text-xs font-semibold tracking-wide">
                    Preview: Sri Lakshmi Kirana & General Store, Bengaluru
                  </span>
                </div>
                <span className="text-[11px] text-slate-300 font-medium">INR Workspace</span>
              </div>

              <div className="p-5 space-y-4">
                <div className="grid grid-cols-3 gap-3">
                  <div className="p-3.5 rounded-xl bg-[#F6F8FC] border border-slate-200/70">
                    <div className="text-[11px] font-medium text-slate-500">Active SKUs</div>
                    <div className="text-xl font-bold text-[#102A43] mt-1">105</div>
                    <div className="text-[11px] text-emerald-600 font-medium mt-0.5">Tracked daily</div>
                  </div>
                  <div className="p-3.5 rounded-xl bg-red-50/70 border border-red-200/70">
                    <div className="text-[11px] font-medium text-red-700">Stock-Out Alerts</div>
                    <div className="text-xl font-bold text-red-700 mt-1">8 Critical</div>
                    <div className="text-[11px] text-red-600 font-medium mt-0.5">Next 3 days</div>
                  </div>
                  <div className="p-3.5 rounded-xl bg-teal-50/70 border border-teal-200/70">
                    <div className="text-[11px] font-medium text-[#008F83]">Selected Model</div>
                    <div className="text-xl font-bold text-[#102A43] mt-1">XGBoost</div>
                    <div className="text-[11px] text-[#008F83] font-medium mt-0.5">Validated on test</div>
                  </div>
                </div>

                {/* Mini visual demand bars */}
                <div className="p-4 rounded-xl border border-slate-200/80 bg-white">
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-semibold text-[#102A43]">
                      Sample 7-Day Forecast & Depletion Signal
                    </span>
                    <span className="text-[11px] text-[#176BCA] font-medium">Cooking Oil • 1L</span>
                  </div>
                  <div className="flex items-end gap-2 h-24">
                    {[52, 48, 56, 61, 68, 84, 79].map((h, i) => (
                      <div key={i} className="flex-1 h-full flex flex-col justify-end items-center gap-1">
                        <div
                          className={`w-full rounded-t-md ${
                            i >= 5 ? 'bg-[#008F83]' : 'bg-[#176BCA]'
                          }`}
                          style={{ height: `${h}%` }}
                        />
                        <span className="text-[10px] text-slate-400">
                          {['M', 'T', 'W', 'T', 'F', 'S', 'S'][i]}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs bg-amber-50 border border-amber-200/80 rounded-lg px-3.5 py-2.5 text-amber-900">
                  <span>
                    <strong>OCR Check:</strong> Detected +14% supplier hike on Sunflower Oil
                  </span>
                  <span className="font-semibold text-amber-700">Verified</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Problem Statement */}
      <section className="bg-white border-y border-slate-200/80 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl mb-8">
            <h2 className="text-2xl font-bold text-[#102A43]">
              Why Kirana Stores Lose Margin Without Inventory Intelligence
            </h2>
            <p className="text-sm text-slate-600 mt-2">
              India&apos;s micro-retailers manage hundreds of fast-moving staples manually, leading to
              preventable stock-outs, dead capital in slow items, and unverified supplier price hikes.
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                title: 'Manual Paper Invoices',
                desc: 'Distributor bills arrive as paper slips or PDFs with arithmetic errors, missing GST details, or unannounced unit price increases.',
              },
              {
                title: 'Reactive Reordering',
                desc: 'Merchants discover shortages only after shelves empty — especially ahead of weekend spikes and Indian festival cycles.',
              },
              {
                title: 'Trapped Working Capital',
                desc: 'Slow-moving SKUs tie up cash while dairy and snacks quietly approach expiry without FEFO visibility.',
              },
            ].map((item) => (
              <div key={item.title} className="p-5 rounded-xl bg-[#F6F8FC] border border-slate-200/80">
                <h3 className="text-sm font-bold text-[#102A43] mb-2">{item.title}</h3>
                <p className="text-xs text-slate-600 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <h2 className="text-2xl font-bold text-[#102A43] mb-8">Core Platform Capabilities</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[
            {
              icon: BarChart3,
              title: 'Live Merchant Analytics',
              desc: 'Database-backed KPIs, date range filters, category stock distribution, expiry alerts, and sales trends in INR.',
            },
            {
              icon: FileScan,
              title: 'Invoice OCR & Consistency Checks',
              desc: 'Upload JPG, PNG, or PDF bills. Detect duplicate hashes, arithmetic mismatches, missing fields, and supplier price hikes.',
            },
            {
              icon: TrendingUp,
              title: 'ML Demand Forecasting',
              desc: 'Chronological train/validation/test pipeline comparing Moving Average, Random Forest, and XGBoost with MAE, RMSE, and WAPE.',
            },
            {
              icon: AlertTriangle,
              title: 'Stock-Out Depletion Radar',
              desc: 'Predict stock-out dates, shortage units, and days of inventory coverage with grounded plain-language explanations.',
            },
            {
              icon: Sparkles,
              title: 'AI Insights & Local NL Query',
              desc: 'Ask natural-language questions about top movers, shortages, price increases, and expiry directly against SQLite.',
            },
            {
              icon: Sliders,
              title: 'What-If Scenario Simulator',
              desc: 'Test demand surges, festival multipliers, and supplier delivery delays without altering baseline ML predictions.',
            },
          ].map((cap) => {
            const Icon = cap.icon;
            return (
              <div
                key={cap.title}
                className="bg-white p-5 rounded-xl border border-slate-200/80 shadow-sm hover:border-[#176BCA]/40 transition"
              >
                <div className="w-10 h-10 rounded-lg bg-blue-50 text-[#176BCA] flex items-center justify-center mb-3.5">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-bold text-[#102A43]">{cap.title}</h3>
                <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{cap.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="bg-white border-t border-slate-200/80 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <h2 className="text-2xl font-bold text-[#102A43] mb-8">How StockUp AI Works</h2>
          <div className="grid sm:grid-cols-4 gap-5">
            {[
              { step: '01', title: 'Launch Seeded Store', desc: 'Open Sri Lakshmi Kirana with 12 months of synthetic sales and 105 SKUs.' },
              { step: '02', title: 'Scan Invoices', desc: 'Upload a sample distributor bill, verify OCR lines & price alerts, and update stock.' },
              { step: '03', title: 'Forecast & Detect', desc: 'Run XGBoost/RF demand forecasts and inspect upcoming stock-out dates.' },
              { step: '04', title: 'Simulate & Export', desc: 'Test supplier delay scenarios and export PDF/CSV reports for store action.' },
            ].map((s) => (
              <div key={s.step} className="p-5 rounded-xl bg-[#F6F8FC] border border-slate-200/80">
                <span className="text-xs font-bold text-[#008F83]">{s.step}</span>
                <h3 className="text-sm font-bold text-[#102A43] mt-1">{s.title}</h3>
                <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Team & Hackathon Footer */}
      <footer className="bg-[#102A43] text-slate-300 py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div>
            <StockUpLogo size={30} lightText />
            <p className="text-xs text-slate-400 mt-2 max-w-lg">
              Developed for the Paytm Build for India AI Hackathon, Bengaluru. StockUp AI is an
              independent prototype using completely synthetic merchant data with no official Paytm
              partnership or real financial integrations.
            </p>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-xl px-5 py-3.5 text-xs space-y-1">
            <div className="font-semibold text-white flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-[#008F83]" />
              Team StockUp
            </div>
            <div>Charmi Seera — Team Lead</div>
            <div>Hameed Shaik — Team Member</div>
          </div>
        </div>
      </footer>
    </div>
  );
};
