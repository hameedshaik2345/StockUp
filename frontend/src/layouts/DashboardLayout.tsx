import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  FileScan,
  Package,
  TrendingUp,
  AlertTriangle,
  Sparkles,
  Sliders,
  FileSpreadsheet,
  Settings,
  ChevronLeft,
  ChevronRight,
  Menu,
  X,
  Store,
  Home,
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { StockUpLogo } from '../components/Logo';
import { useDemo } from '../context/DemoContext';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Merchant Dashboard', icon: LayoutDashboard },
  { to: '/invoices', label: 'Invoice Intelligence', icon: FileScan },
  { to: '/inventory', label: 'Inventory', icon: Package },
  { to: '/forecasting', label: 'Demand Forecasting', icon: TrendingUp },
  { to: '/stockouts', label: 'Stock-Out Alerts', icon: AlertTriangle },
  { to: '/insights', label: 'AI Insights & Query', icon: Sparkles },
  { to: '/simulator', label: 'What-If Simulator', icon: Sliders },
  { to: '/reports', label: 'Reports & Export', icon: FileSpreadsheet },
  { to: '/settings', label: 'Settings & Demo', icon: Settings },
];

export const DashboardLayout: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { currentStore, stores, storeId, setStoreId } = useDemo();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex bg-[#F6F8FC] text-[#102A43]">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:flex flex-col bg-[#102A43] text-white transition-all duration-200 shrink-0 ${
          collapsed ? 'w-[74px]' : 'w-64'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-white/10">
          <button
            onClick={() => navigate('/')}
            className="text-left focus:outline-none"
            title="Back to Landing Page"
          >
            <StockUpLogo size={32} lightText compact={collapsed} />
          </button>
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="p-1.5 rounded-lg text-slate-300 hover:text-white hover:bg-white/10 transition"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 py-4 px-2.5 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-[#176BCA] text-white shadow-sm'
                      : 'text-slate-300 hover:text-white hover:bg-white/10'
                  }`
                }
                title={collapsed ? item.label : undefined}
              >
                <Icon className="w-4 h-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-white/10">
          {!collapsed ? (
            <div className="bg-white/5 rounded-lg p-3 text-xs">
              <div className="text-slate-300 font-medium mb-1">Active Demo Store</div>
              <div className="font-semibold text-white truncate">
                {currentStore?.store_name || 'Sri Lakshmi Kirana'}
              </div>
              <div className="text-slate-400 truncate mt-0.5">
                {currentStore?.location || 'Bengaluru, Karnataka'}
              </div>
              <span className="inline-block mt-2 px-2 py-0.5 rounded bg-[#008F83]/25 text-teal-200 text-[10px] font-semibold">
                SYNTHETIC DEMO DATA
              </span>
            </div>
          ) : (
            <div className="flex justify-center">
              <Store className="w-5 h-5 text-teal-300" />
            </div>
          )}
        </div>
      </aside>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <div className="fixed inset-0 z-40 lg:hidden flex">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              className="fixed inset-0 bg-slate-900/50"
            />
            <motion.aside
              initial={{ x: -260 }}
              animate={{ x: 0 }}
              exit={{ x: -260 }}
              transition={{ duration: 0.2 }}
              className="relative w-64 bg-[#102A43] text-white flex flex-col z-50 h-full"
            >
              <div className="h-16 px-4 flex items-center justify-between border-b border-white/10">
                <StockUpLogo size={30} lightText />
                <button
                  onClick={() => setMobileOpen(false)}
                  className="p-1.5 text-slate-300 hover:text-white"
                  aria-label="Close navigation"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
              <nav className="flex-1 py-4 px-2.5 space-y-1 overflow-y-auto">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      onClick={() => setMobileOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                          isActive
                            ? 'bg-[#176BCA] text-white'
                            : 'text-slate-300 hover:text-white hover:bg-white/10'
                        }`
                      }
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span>{item.label}</span>
                    </NavLink>
                  );
                })}
              </nav>
            </motion.aside>
          </div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-x-hidden">
        {/* Top Bar */}
        <header className="h-16 bg-white border-b border-slate-200/80 px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-[#102A43] truncate">
                  {currentStore?.store_name || 'Sri Lakshmi Kirana & General Store'}
                </span>
                <span className="hidden sm:inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-teal-50 text-[#008F83] border border-teal-200">
                  Demo Merchant
                </span>
              </div>
              <div className="text-xs text-slate-500 truncate">
                {currentStore?.merchant_name} • {currentStore?.location}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {stores.length > 0 && (
              <select
                value={storeId}
                onChange={(e) => setStoreId(e.target.value)}
                aria-label="Switch demo store"
                className="hidden sm:block text-xs font-medium bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5 text-[#102A43] focus:outline-none focus:ring-2 focus:ring-[#176BCA]"
              >
                {stores.map((s) => (
                  <option key={s.store_id} value={s.store_id}>
                    {s.store_name} ({s.location.split(',')[1]?.trim() || s.store_id})
                  </option>
                ))}
              </select>
            )}
            <button
              onClick={() => navigate('/')}
              className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-[#102A43] px-2.5 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 transition"
            >
              <Home className="w-3.5 h-3.5" />
              <span className="hidden md:inline">Home</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            <Outlet />
          </motion.div>
        </main>
      </div>
    </div>
  );
};
