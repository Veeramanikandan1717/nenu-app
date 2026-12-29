import { Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import type { CategoryInfo, ListParams } from "../../api/types";
import { Select } from "../ui/Select";

// One "Type" select covers the useful kind/direction combinations.
const TYPES: { value: string; label: string; kind?: string; direction?: string }[] = [
  { value: "", label: "All types" },
  { value: "income", label: "Income", kind: "income" },
  { value: "expense", label: "Expenses", kind: "expense" },
  { value: "expense:out", label: "Spending only", kind: "expense", direction: "out" },
  { value: "expense:in", label: "Refunds & money back", kind: "expense", direction: "in" },
  { value: "transfer", label: "Transfers (not counted)", kind: "transfer" },
  { value: "investment", label: "Investments (not counted)", kind: "investment" },
  { value: "excluded", label: "Failed payments (not counted)", kind: "excluded" },
];

export function typeValue(p: ListParams): string {
  return [p.kind, p.direction].filter(Boolean).join(":");
}

export function Toolbar({
  params,
  categories,
  onChange,
  onClear,
  hasFilters,
}: {
  params: ListParams;
  categories: CategoryInfo[];
  onChange: (patch: Record<string, string | undefined>, opts?: { replace?: boolean }) => void;
  onClear: () => void;
  hasFilters: boolean;
}) {
  // The search box writes to the URL after a short pause, not on every key.
  const [text, setText] = useState(params.q ?? "");
  useEffect(() => setText(params.q ?? ""), [params.q]);
  useEffect(() => {
    const value = text.trim() || undefined;
    if (value === params.q) return;
    const t = setTimeout(() => onChange({ q: value }, { replace: true }), 300);
    return () => clearTimeout(t);
  }, [text, params.q, onChange]);

  const type = typeValue(params);
  const known = TYPES.some((t) => t.value === type);

  return (
    <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-5 py-4">
      <label className="relative min-w-60 flex-1">
        <span className="sr-only">Search transactions</span>
        <Search size={14} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
        <input
          type="search"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Search description, merchant, category or reference"
          className="h-9 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-xs text-slate-800 shadow-sm placeholder:text-slate-400 hover:border-slate-300"
        />
      </label>

      <Select aria-label="Category" value={params.category ?? ""} onChange={(e) => onChange({ category: e.target.value || undefined })} className="w-48">
        <option value="">All categories</option>
        {(["spending", "income", "not_counted"] as const).map((g) => (
          <optgroup key={g} label={g === "not_counted" ? "Not counted" : g === "income" ? "Income" : "Spending"}>
            {categories
              .filter((c) => c.group === g)
              .map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name} ({c.count})
                </option>
              ))}
          </optgroup>
        ))}
      </Select>

      <Select
        aria-label="Type"
        value={known ? type : ""}
        onChange={(e) => {
          const t = TYPES.find((x) => x.value === e.target.value);
          onChange({ kind: t?.kind, direction: t?.direction });
        }}
        className="w-52"
      >
        {TYPES.map((t) => (
          <option key={t.value} value={t.value}>
            {t.label}
          </option>
        ))}
      </Select>

      <Select aria-label="Data quality" value={params.quality ?? ""} onChange={(e) => onChange({ quality: e.target.value || undefined })} className="w-44">
        <option value="">Any data quality</option>
        <option value="issues">Fixed or needs review</option>
        <option value="fixed">Fixed on import</option>
        <option value="needs_review">Needs review</option>
        <option value="ok">Clean rows only</option>
      </Select>

      <button
        type="button"
        aria-pressed={params.changed === "true"}
        onClick={() => onChange({ changed: params.changed ? undefined : "true" })}
        className={`inline-flex h-9 items-center gap-1.5 rounded-lg border px-3 text-xs font-medium shadow-sm transition-colors ${
          params.changed ? "border-blue-300 bg-blue-50 text-blue-800" : "border-slate-200 bg-white text-slate-700 hover:border-slate-300"
        }`}
      >
        <span className="size-2 rounded-full bg-blue-600" aria-hidden />
        Changed by you
      </button>

      {hasFilters && (
        <button type="button" onClick={onClear} className="inline-flex h-9 items-center gap-1 px-2 text-xs font-bold text-blue-600 hover:text-blue-700">
          <X size={13} /> Clear filters
        </button>
      )}
    </div>
  );
}
