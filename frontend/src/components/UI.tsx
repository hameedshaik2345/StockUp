import React from 'react';
import { AlertCircle, CheckCircle2, Info, AlertTriangle, X } from 'lucide-react';
import { useDemo } from '../context/DemoContext';

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const styles: Record<string, string> = {
    Healthy: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    'Low stock': 'bg-amber-50 text-amber-700 border-amber-200',
    Critical: 'bg-red-50 text-red-700 border-red-200',
    Overstocked: 'bg-blue-50 text-blue-700 border-blue-200',
    verified: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        styles[status] || 'bg-slate-100 text-slate-700 border-slate-200'
      }`}
    >
      {status}
    </span>
  );
};

export const SkeletonCard: React.FC<{ className?: string }> = ({ className = 'h-28' }) => (
  <div className={`animate-pulse bg-white border border-slate-200/80 rounded-xl p-5 ${className}`}>
    <div className="h-3 w-24 bg-slate-200 rounded mb-3" />
    <div className="h-7 w-32 bg-slate-200 rounded mb-2" />
    <div className="h-3 w-20 bg-slate-100 rounded" />
  </div>
);

export const EmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="bg-white border border-slate-200/80 rounded-xl p-10 text-center flex flex-col items-center">
    <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center mb-3">
      {icon}
    </div>
    <h3 className="text-sm font-semibold text-[#102A43]">{title}</h3>
    <p className="text-xs text-slate-500 mt-1 max-w-md">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const ErrorBanner: React.FC<{ message: string; onRetry?: () => void }> = ({
  message,
  onRetry,
}) => (
  <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-center justify-between gap-4 text-red-800">
    <div className="flex items-center gap-3 text-sm">
      <AlertCircle className="w-5 h-5 text-red-600 shrink-0" />
      <span>{message}</span>
    </div>
    {onRetry && (
      <button
        onClick={onRetry}
        className="px-3 py-1.5 text-xs font-semibold bg-white border border-red-200 rounded-lg hover:bg-red-100 transition"
      >
        Retry
      </button>
    )}
  </div>
);

export const ToastContainer: React.FC = () => {
  const { toasts, dismissToast } = useDemo();
  if (!toasts.length) return null;

  const iconMap = {
    success: <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />,
    error: <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />,
    warning: <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />,
    info: <Info className="w-4 h-4 text-[#176BCA] shrink-0" />,
  };

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none">
      {toasts.map((t) => (
        <div
          key={t.id}
          className="pointer-events-auto bg-white border border-slate-200 shadow-lg rounded-xl px-4 py-3 flex items-start gap-3 text-sm text-[#102A43]"
        >
          <div className="mt-0.5">{iconMap[t.type]}</div>
          <div className="flex-1 text-xs leading-relaxed font-medium">{t.message}</div>
          <button
            onClick={() => dismissToast(t.id)}
            className="text-slate-400 hover:text-slate-600"
            aria-label="Dismiss notification"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      ))}
    </div>
  );
};
