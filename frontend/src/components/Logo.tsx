import React from 'react';

interface LogoProps {
  size?: number;
  lightText?: boolean;
  compact?: boolean;
}

export const StockUpLogo: React.FC<LogoProps> = ({
  size = 34,
  lightText = false,
  compact = false,
}) => {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-label="StockUp AI Logo"
      >
        <rect width="40" height="40" rx="10" fill="#102A43" />
        <rect
          x="8"
          y="21"
          width="6"
          height="11"
          rx="2"
          fill="#176BCA"
        />
        <rect
          x="17"
          y="15"
          width="6"
          height="17"
          rx="2"
          fill="#008F83"
        />
        <rect
          x="26"
          y="9"
          width="6"
          height="23"
          rx="2"
          fill="#38BDF8"
        />
        <path
          d="M9 14L19 9L29 6"
          stroke="#FFFFFF"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
        <circle cx="29" cy="6" r="2.2" fill="#FFFFFF" />
      </svg>
      {!compact && (
        <div className="leading-tight">
          <div
            className={`text-base font-bold tracking-tight ${
              lightText ? 'text-white' : 'text-[#102A43]'
            }`}
          >
            StockUp <span className="text-[#008F83]">AI</span>
          </div>
          <div
            className={`text-[10px] font-medium tracking-wide uppercase ${
              lightText ? 'text-slate-300' : 'text-slate-500'
            }`}
          >
            Kirana Intelligence
          </div>
        </div>
      )}
    </div>
  );
};
