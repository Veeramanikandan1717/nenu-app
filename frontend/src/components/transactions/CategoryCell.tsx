import { ChevronDown, RotateCcw } from "lucide-react";
import type { CategoryInfo, Transaction } from "../../api/types";

const GROUPS: { id: CategoryInfo["group"]; label: string }[] = [
  { id: "spending", label: "Spending" },
  { id: "income", label: "Income" },
  { id: "not_counted", label: "Not counted" },
];

/** Inline category picker. A blue dot marks a user correction, with a reset button next to it. */
export function CategoryCell({
  txn,
  categories,
  busy,
  onChange,
  onReset,
}: {
  txn: Transaction;
  categories: CategoryInfo[];
  busy: boolean;
  onChange: (category: string) => void;
  onReset: () => void;
}) {
  const changed = txn.user_changed;
  return (
    <div className="flex items-center gap-1.5">
      <span className="relative inline-flex">
        {changed && (
          <span
            className="absolute -left-1 -top-1 z-10 size-2 rounded-full bg-blue-600 ring-2 ring-white"
            title={`Changed by you · was ${txn.auto_category}`}
            aria-hidden
          />
        )}
        <select
          aria-label={`Category for ${txn.merchant ?? txn.description}`}
          value={txn.category}
          disabled={busy || categories.length === 0}
          onChange={(e) => onChange(e.target.value)}
          className={`h-8 w-40 cursor-pointer appearance-none truncate rounded-lg border bg-white pl-2.5 pr-7 text-xs font-medium transition-colors disabled:cursor-wait disabled:opacity-60 ${
            changed ? "border-blue-300 text-blue-800" : "border-slate-200 text-slate-700 hover:border-slate-300"
          }`}
        >
          {categories.length === 0 && <option>{txn.category}</option>}
          {GROUPS.map((g) => (
            <optgroup key={g.id} label={g.label}>
              {categories
                .filter((c) => c.group === g.id)
                .map((c) => (
                  // Income categories only fit money coming in; the server refuses them on a debit.
                  <option key={c.name} value={c.name} disabled={c.money_in_only && txn.amount < 0}>
                    {c.name}
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
        <ChevronDown size={13} className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-slate-400" />
      </span>
      {changed && (
        <button
          type="button"
          onClick={onReset}
          disabled={busy}
          title={`Reset to ${txn.auto_category}`}
          aria-label={`Reset category to ${txn.auto_category}`}
          className="rounded-md p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-blue-600 disabled:opacity-50"
        >
          <RotateCcw size={13} />
        </button>
      )}
    </div>
  );
}
