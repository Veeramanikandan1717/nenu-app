import type { Dashboard } from "../../api/types";
import { formatCompact, formatPaise } from "../../lib/format";
import { Card, CardHeader } from "../ui/Card";

export function TopMerchants({ merchants }: { merchants: Dashboard["top_merchants"] }) {
  return (
    <Card>
      <CardHeader title="Top merchants" description="Largest spending, both accounts" />
      <ol className="space-y-3 px-6 pb-6">
        {merchants.length === 0 && <li className="text-xs text-slate-500">No spending in this period.</li>}
        {merchants.map((m) => (
          <li key={m.merchant} className="flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-semibold text-slate-700">{m.merchant}</p>
              <p className="mt-0.5 text-[10px] text-slate-400">{m.count} transactions</p>
            </div>
            <span className="tabular font-mono text-xs font-semibold text-slate-800" title={formatPaise(m.expenses)}>
              {formatCompact(m.expenses)}
            </span>
          </li>
        ))}
      </ol>
    </Card>
  );
}
