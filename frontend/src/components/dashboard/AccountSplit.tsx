import { CreditCard, Landmark } from "lucide-react";
import type { Dashboard } from "../../api/types";
import { formatCompact, formatPaise } from "../../lib/format";
import { Card, CardHeader } from "../ui/Card";

const COLORS: Record<string, string> = { bank: "bg-blue-600", card: "bg-slate-900" };

export function AccountSplit({ accounts }: { accounts: Dashboard["accounts"] }) {
  const total = accounts.reduce((n, a) => n + Math.max(0, a.expenses), 0) || 1;
  return (
    <Card>
      <CardHeader title="Account split" description="Where the spending was paid from" />
      <div className="px-6 pb-6">
        <div className="mb-4 flex h-2 overflow-hidden rounded-full bg-slate-100" aria-hidden>
          {accounts.map((a) => (
            <div key={a.account} className={COLORS[a.account] ?? "bg-slate-400"} style={{ width: `${(Math.max(0, a.expenses) / total) * 100}%` }} />
          ))}
        </div>
        <div className="grid grid-cols-2 gap-4">
          {accounts.map((a) => (
            <div key={a.account}>
              <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
                {a.account === "bank" ? <Landmark size={12} className="text-blue-600" /> : <CreditCard size={12} className="text-slate-900" />}
                {a.name}
              </div>
              <p className="tabular mt-1 font-mono text-sm font-bold text-slate-900" title={formatPaise(a.expenses)}>
                {formatCompact(a.expenses)}
              </p>
              <p className="text-[10px] text-slate-400">{a.expense_count} transactions</p>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}
