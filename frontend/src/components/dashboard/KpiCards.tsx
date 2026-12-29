import { ArrowDownRight, ArrowUpRight, IndianRupee, PiggyBank } from "lucide-react";
import type { ReactNode } from "react";
import type { Dashboard } from "../../api/types";
import { formatCompact, formatPaise, formatPercent } from "../../lib/format";
import { Badge } from "../ui/Badge";
import { Card } from "../ui/Card";

const ICON_TONE = {
  green: "bg-emerald-50 text-emerald-700",
  rose: "bg-rose-50 text-rose-700",
  indigo: "bg-indigo-50 text-indigo-700",
};

function Kpi(props: {
  label: string;
  value: string;
  exact: string;
  icon: ReactNode;
  tone: keyof typeof ICON_TONE;
  subtext: string;
  badge?: ReactNode;
}) {
  return (
    <Card className="p-5 transition-all duration-200 hover:-translate-y-0.5 hover:border-slate-300">
      <span className={`flex size-8 items-center justify-center rounded-lg ${ICON_TONE[props.tone]}`}>{props.icon}</span>
      <p className="mt-5 text-xs font-semibold uppercase tracking-[0.08em] text-slate-500">{props.label}</p>
      <p className="tabular mt-1 font-mono text-[25px] font-bold tracking-[-0.05em] text-slate-950" title={props.exact}>
        {props.value}
      </p>
      <div className="mt-3 flex min-h-5 items-center justify-between gap-2">
        <span className="text-[11px] text-slate-500">{props.subtext}</span>
        {props.badge}
      </div>
    </Card>
  );
}

/** Change vs the previous period of the same length; only when that period has full data. */
function Change({ now, before, higherIsGood }: { now: number; before: number; higherIsGood: boolean }) {
  if (before === 0) return null;
  const ratio = (now - before) / Math.abs(before);
  const good = ratio === 0 ? null : ratio > 0 === higherIsGood;
  return (
    <Badge tone={good === null ? "neutral" : good ? "good" : "bad"} title="Compared with the period of the same length just before">
      {ratio >= 0 ? "+" : "−"}
      {formatPercent(Math.abs(ratio))} vs prev
    </Badge>
  );
}

export function KpiCards({ data }: { data: Dashboard }) {
  const { totals: t, previous: p } = data;
  const prev = p?.complete ? p : null;
  const months = data.period?.months ?? 0;
  const spending = data.accounts.reduce((n, a) => n + a.expense_count, 0);
  const periodText = months === 1 ? "1 month" : `${months} months`;

  return (
    <section aria-label="Totals" className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Kpi
        label="Income"
        value={formatCompact(t.income)}
        exact={formatPaise(t.income)}
        icon={<ArrowUpRight size={16} />}
        tone="green"
        subtext={`${periodText} · salary, bonus, interest`}
        badge={prev && <Change now={t.income} before={prev.income} higherIsGood />}
      />
      <Kpi
        label="Expenses"
        value={formatCompact(t.expenses)}
        exact={`${formatPaise(t.expenses)} (spent ${formatPaise(t.expenses_gross)} − money back ${formatPaise(t.refunds)})`}
        icon={<ArrowDownRight size={16} />}
        tone="rose"
        subtext={`${spending} transactions`}
        badge={prev ? <Change now={t.expenses} before={prev.expenses} higherIsGood={false} /> : t.refunds > 0 && <Badge title="Refunds and money paid back by friends">{formatCompact(t.refunds)} back</Badge>}
      />
      <Kpi
        label="Net savings"
        value={`${t.net >= 0 ? "+" : "−"}${formatCompact(Math.abs(t.net))}`}
        exact={formatPaise(t.net)}
        icon={<IndianRupee size={16} />}
        tone={t.net >= 0 ? "green" : "rose"}
        subtext={t.net >= 0 ? "Positive cash flow" : "Negative cash flow"}
        badge={t.income > 0 && <Badge tone={t.net >= 0 ? "good" : "bad"}>{formatPercent(t.net / t.income)} of income</Badge>}
      />
      <Kpi
        label="Invested"
        value={formatCompact(t.invested)}
        exact={formatPaise(t.invested)}
        icon={<PiggyBank size={16} />}
        tone="indigo"
        subtext="SIP, not counted as expense"
        badge={t.income > 0 && t.invested > 0 && <Badge>{formatPercent(t.invested / t.income)} of income</Badge>}
      />
    </section>
  );
}
