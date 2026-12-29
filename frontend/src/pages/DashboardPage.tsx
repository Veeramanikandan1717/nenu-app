import { useTitle } from "../lib/useTitle";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router";
import { api } from "../api/client";
import { AccountSplit } from "../components/dashboard/AccountSplit";
import { CategoryBreakdown } from "../components/dashboard/CategoryBreakdown";
import { KpiCards } from "../components/dashboard/KpiCards";
import { MoneyNotCounted } from "../components/dashboard/MoneyNotCounted";
import { MonthlyChart } from "../components/dashboard/MonthlyChart";
import { LoadingState, MessageState } from "../components/dashboard/States";
import { TopMerchants } from "../components/dashboard/TopMerchants";
import { periodLabel } from "../lib/format";
import { linkWith, useFilters } from "../state/filters";

export function DashboardPage() {
  const { filters, update } = useFilters();
  useTitle(`Overview · ${periodLabel(filters.from, filters.to)}`);
  const navigate = useNavigate();
  const q = useQuery({ queryKey: ["dashboard", filters], queryFn: () => api.dashboard(filters), placeholderData: keepPreviousData });
  const d = q.data;

  // Click-through keeps the account filter and narrows to one month / one category.
  const openMonth = (month: string) => navigate(`/transactions${linkWith({ account: filters.account }, { from: month, to: month })}`);
  const openCategory = (category: string) => navigate(`/transactions${linkWith(filters, { category })}`);
  const accountName = d?.accounts.length === 1 ? d.accounts[0].name : "both accounts";

  return (
    <main className="mx-auto max-w-[1440px] px-5 py-7 lg:px-8">
      <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.16em] text-blue-600">
            <span className="size-1.5 rounded-full bg-blue-600" />
            Personal overview
          </div>
          <h1 className="font-heading text-3xl font-bold tracking-[-0.04em] text-slate-950">
            Overview<span className="text-blue-600">.</span>
          </h1>
          <p className="mt-2 text-sm text-slate-500">Income and spending across {accountName}.</p>
        </div>
        <div className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-500">
          {periodLabel(d?.period?.from, d?.period?.to)}
        </div>
      </div>

      {q.isError ? (
        <MessageState kind="error" detail={(q.error as Error).message} onAction={() => q.refetch()} />
      ) : !d ? (
        <LoadingState />
      ) : d.totals.transaction_count === 0 ? (
        <MessageState kind="empty" onAction={() => update({ account: undefined, from: undefined, to: undefined })} />
      ) : (
        <div className={q.isFetching && q.isPlaceholderData ? "opacity-60 transition-opacity" : "transition-opacity"}>
          <KpiCards data={d} />
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-8">
              <MonthlyChart months={d.monthly} onOpenMonth={openMonth} />
              <MoneyNotCounted nc={d.not_counted} />
            </div>
            <div className="space-y-6 lg:col-span-4">
              <CategoryBreakdown categories={d.categories} total={d.totals.expenses} onOpenCategory={openCategory} />
              <AccountSplit accounts={d.accounts} />
              <TopMerchants merchants={d.top_merchants} />
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
