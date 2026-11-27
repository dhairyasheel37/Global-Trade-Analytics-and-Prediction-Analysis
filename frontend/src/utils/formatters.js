/**
 * Shared financial, numeric, and trade volume formatters across the TradeAnalytics SPA.
 */

export function formatCurrency(val, { decimals = 2, spaced = true } = {}) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "$0.00";
  const num = Number(val);
  const abs = Math.abs(num);
  const sign = num < 0 ? "-" : "";
  const gap = spaced ? " " : "";
  if (abs >= 1e12) return `${sign}$${(abs / 1e12).toFixed(decimals)}${gap}T`;
  if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(decimals)}${gap}B`;
  if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(Math.min(decimals, 1))}${gap}M`;
  return `${sign}$${abs.toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
}

export function formatCompactNumber(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "0";
  return Number(val).toLocaleString();
}
