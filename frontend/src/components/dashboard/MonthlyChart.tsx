import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { MouseHandlerDataParam } from "recharts";
import type { MonthPoint } from "../../api/types";
import { formatAxis, formatPaise, longMonth, monthName } from "../../lib/format";
import { Card, CardHeader } from "../ui/Card";

interface Row {
  month: string;
  label: string;
  income: number; // rupees, for the chart scale
  expenses: number;
}

function ChartTooltip({ active, payload }: { active?: boolean; payload?: { payload: Row }[] }) {
  if (!active || !payload?.length) return null;
  const r = payload[0].payload;
  const net = Math.round((r.income - r.expenses) * 100);
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-3 shadow-xl">
      <p className="text-xs font-bold text-slate-900">{longMonth(r.month)}</p>
      <p className="mt-2 text-[11px] text-emerald-600">
        Income <strong className="tabular font-mono">{formatPaise(Math.round(r.income * 100))}</strong>
      </p>
      <p className="text-[11px] text-rose-600">
        Expenses <strong className="tabular font-mono">{formatPaise(Math.round(r.expenses * 100))}</strong>
      </p>
      <p className="mt-1 border-t border-slate-100 pt-1 text-[11px] font-semibold text-slate-700">
        Net <span className="tabular font-mono">{formatPaise(net)}</span>
      </p>
      <p className="mt-1 text-[10px] text-slate-400">Click to see its transactions</p>
    </div>
  );
}

export function MonthlyChart({ months, onOpenMonth }: { months: MonthPoint[]; onOpenMonth: (month: string) => void }) {
  const [hovered, setHovered] = useState<string | null>(null);
  const data: Row[] = months.map((m) => ({ month: m.month, label: monthName(m.month), income: m.income / 100, expenses: m.expenses / 100 }));
  const spansYears = months.length > 0 && months[0].month.slice(0, 4) !== months[months.length - 1].month.slice(0, 4);

  const indexOf = (s: MouseHandlerDataParam) => (typeof s?.activeIndex === "number" ? s.activeIndex : s?.activeIndex != null ? Number(s.activeIndex) : -1);

  return (
    <Card>
      <CardHeader
        title="Income & expenses"
        description="Click a month to see every transaction in it"
        divider
        action={
          <div className="flex gap-4 text-[11px] font-medium text-slate-500" aria-hidden>
            <span className="flex items-center gap-1.5">
              <i className="size-2 rounded-sm bg-income" />
              Income
            </span>
            <span className="flex items-center gap-1.5">
              <i className="size-2 rounded-sm bg-expense" />
              Expenses
            </span>
          </div>
        }
      />
      <div className="p-6">
        <div className="h-[320px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={data}
              margin={{ top: 14, right: 4, left: 4, bottom: 0 }}
              onMouseMove={(s) => {
                const i = indexOf(s);
                setHovered(i >= 0 ? data[i]?.month ?? null : null);
              }}
              onMouseLeave={() => setHovered(null)}
              onClick={(s) => {
                const i = indexOf(s);
                if (i >= 0 && data[i]) onOpenMonth(data[i].month);
              }}
              style={{ cursor: "pointer" }}
            >
              <CartesianGrid vertical={false} stroke="#E2E8F0" strokeDasharray="3 4" />
              <XAxis
                dataKey="label"
                axisLine={false}
                tickLine={false}
                tick={{ fontSize: 11, fill: "#64748B" }}
                tickFormatter={(label: string, i: number) => (spansYears && (i === 0 || data[i]?.month.endsWith("-01")) ? `${label} ${data[i].month.slice(2, 4)}` : label)}
              />
              <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: "#94A3B8" }} tickFormatter={formatAxis} width={52} />
              <Tooltip cursor={{ fill: "#F8FAFC" }} content={<ChartTooltip />} />
              <Bar dataKey="income" name="Income" fill="#16A34A" radius={[4, 4, 0, 0]} barSize={12} isAnimationActive={false} />
              <Bar dataKey="expenses" name="Expenses" radius={[4, 4, 0, 0]} barSize={12} isAnimationActive={false}>
                {data.map((r) => (
                  <Cell
                    key={r.month}
                    fill={r.month === hovered ? "#BE123C" : "#E11D48"}
                    stroke={r.month === hovered ? "#0F172A" : "none"}
                    strokeDasharray={r.month === hovered ? "3 3" : undefined}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        {/* Keyboard and screen-reader route to the same click-through. */}
        <nav aria-label="Open a month" className="mt-3 flex flex-wrap items-center gap-x-1 gap-y-1 text-[11px] text-slate-400">
          <span className="mr-1">Open a month:</span>
          {months.map((m) => (
            <button key={m.month} type="button" onClick={() => onOpenMonth(m.month)} className="rounded px-1 hover:bg-slate-100 hover:text-slate-700" aria-label={`Transactions in ${longMonth(m.month)}`}>
              {monthName(m.month)}
            </button>
          ))}
        </nav>
      </div>
    </Card>
  );
}
