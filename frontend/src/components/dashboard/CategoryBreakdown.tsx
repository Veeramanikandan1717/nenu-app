import { ChevronDown, ChevronUp } from "lucide-react";
import { useState } from "react";
import type { Dashboard } from "../../api/types";
import { formatPaiseWhole, formatPercent } from "../../lib/format";
import { Card, CardHeader } from "../ui/Card";

const SHOW = 8;

export function CategoryBreakdown({ categories, total, onOpenCategory }: { categories: Dashboard["categories"]; total: number; onOpenCategory: (c: string) => void }) {
  const [all, setAll] = useState(false);
  const top = categories[0]?.expenses || 1;
  const shown = all ? categories : categories.slice(0, SHOW);

  return (
    <Card>
      <CardHeader title="Where it goes" description="Expenses by category · click one to see its transactions" />
      <div className="space-y-4 px-6 pb-6">
        {categories.length === 0 && <p className="text-xs text-slate-500">No spending in this period.</p>}
        {shown.map((c) => (
          <button key={c.category} type="button" onClick={() => onOpenCategory(c.category)} className="group block w-full text-left" title={`${c.count} transactions · ${total > 0 ? formatPercent(c.expenses / total) : ""} of expenses`}>
            <div className="mb-1.5 flex items-center justify-between gap-3">
              <span className="text-xs font-semibold text-slate-700 group-hover:text-blue-600">{c.category}</span>
              <span className="tabular font-mono text-[11px] font-semibold text-slate-700">{formatPaiseWhole(c.expenses)}</span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-slate-950 transition-all duration-300 group-hover:bg-blue-600"
                style={{ width: `${Math.max(2, (Math.max(0, c.expenses) / top) * 100)}%` }}
              />
            </div>
          </button>
        ))}
        {categories.length > SHOW && (
          <button type="button" onClick={() => setAll(!all)} className="mt-1 inline-flex items-center gap-1 text-xs font-bold text-blue-600 hover:text-blue-700">
            {all ? "Show fewer" : `Show all ${categories.length} categories`}
            {all ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          </button>
        )}
      </div>
    </Card>
  );
}
