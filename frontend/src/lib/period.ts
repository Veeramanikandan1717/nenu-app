// Period choices built from the months that actually have data.

export interface Preset {
  id: string;
  label: string;
  from: string;
  to: string;
}

export function addMonths(ym: string, n: number): string {
  const [y, m] = ym.split("-").map(Number);
  const total = y * 12 + (m - 1) + n;
  return `${Math.floor(total / 12)}-${String((total % 12) + 1).padStart(2, "0")}`;
}

export function monthsBetween(first: string, last: string): string[] {
  const out: string[] = [];
  for (let m = first; m <= last; m = addMonths(m, 1)) out.push(m);
  return out;
}

const later = (a: string, b: string) => (a > b ? a : b);
const earlier = (a: string, b: string) => (a < b ? a : b);

export function presets(first: string, last: string): Preset[] {
  const list: Preset[] = [{ id: "all", label: "All data", from: first, to: last }];
  const span = monthsBetween(first, last).length;
  if (span > 3) list.push({ id: "last3", label: "Last 3 months", from: addMonths(last, -2), to: last });
  if (span > 6) list.push({ id: "last6", label: "Last 6 months", from: addMonths(last, -5), to: last });
  for (let y = Number(first.slice(0, 4)); y <= Number(last.slice(0, 4)); y++) {
    const from = later(first, `${y}-01`);
    const to = earlier(last, `${y}-12`);
    const partial = from !== `${y}-01` || to !== `${y}-12`;
    list.push({ id: `y${y}`, label: partial ? `${y} (part year)` : String(y), from, to });
  }
  return list;
}
