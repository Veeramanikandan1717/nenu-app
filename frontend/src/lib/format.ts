// Indian Rupee formatting with Indian digit grouping (₹1,12,672.00). Inputs are paise.

const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
const rupeesWhole = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

export const formatPaise = (paise: number) => rupees.format(paise / 100);
export const formatPaiseWhole = (paise: number) => rupeesWhole.format(Math.round(paise / 100));

/** Short form for big numbers: ₹11.2L, ₹1.3Cr; smaller amounts in full (₹98,000). */
export function formatCompact(paise: number): string {
  const r = Math.abs(paise) / 100;
  const sign = paise < 0 ? "−" : "";
  if (r >= 1e7) return `${sign}₹${(r / 1e7).toFixed(1)}Cr`;
  if (r >= 1e5) return `${sign}₹${(r / 1e5).toFixed(1)}L`;
  return `${sign}${formatPaiseWhole(Math.abs(paise))}`;
}

/** Chart axis: ₹1.2L / ₹35k */
export function formatAxis(rupeesValue: number): string {
  if (rupeesValue >= 1e5) return `₹${(rupeesValue / 1e5).toFixed(1)}L`;
  if (rupeesValue >= 1e3) return `₹${Math.round(rupeesValue / 1e3)}k`;
  return `₹${rupeesValue}`;
}

export const formatPercent = (ratio: number) => `${(ratio * 100).toFixed(1)}%`;

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** '2026-05' -> 'May' */
export const monthName = (ym: string) => MONTHS[Number(ym.slice(5, 7)) - 1];
/** '2026-05' -> 'May 26' */
export const shortMonth = (ym: string) => `${monthName(ym)} ${ym.slice(2, 4)}`;
/** '2026-05' -> 'May 2026' */
export const longMonth = (ym: string) => `${monthName(ym)} ${ym.slice(0, 4)}`;

export function periodLabel(from?: string | null, to?: string | null): string {
  if (!from || !to) return "All data";
  return from === to ? longMonth(from) : `${longMonth(from)} – ${longMonth(to)}`;
}

/** 'today 10:42', 'yesterday 18:05', or '27 Dec, 09:10' */
export function formatLoadTime(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  const time = d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", hour12: false });
  const days = Math.round((new Date(now.toDateString()).getTime() - new Date(d.toDateString()).getTime()) / 864e5);
  if (days === 0) return `today ${time}`;
  if (days === 1) return `yesterday ${time}`;
  return `${d.toLocaleDateString("en-IN", { day: "numeric", month: "short" })}, ${time}`;
}

/** '2026-05-09' -> '9 May 2026' */
export function formatDate(ymd: string): string {
  const [y, m, d] = ymd.split("-");
  return `${Number(d)} ${MONTHS[Number(m) - 1]} ${y}`;
}
