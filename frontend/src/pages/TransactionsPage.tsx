import { useTitle } from "../lib/useTitle";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ArrowLeft, Inbox } from "lucide-react";
import { useCallback, useEffect, useMemo } from "react";
import { Link } from "react-router";
import { api } from "../api/client";
import { MessageState } from "../components/dashboard/States";
import { Pager } from "../components/transactions/Pager";
import { Toolbar } from "../components/transactions/Toolbar";
import { TransactionTable } from "../components/transactions/TransactionTable";
import { useCategoryChange } from "../components/transactions/useCategoryChange";
import { Card } from "../components/ui/Card";
import { formatPaise, periodLabel } from "../lib/format";
import { linkWith, readListParams, useFilters } from "../state/filters";

const LIST_KEYS = ["category", "kind", "direction", "quality", "changed", "q"] as const;

export function TransactionsPage() {
  const { filters, params: url, update } = useFilters();
  const params = useMemo(() => readListParams(url), [url]);

  const meta = useQuery({ queryKey: ["meta"], queryFn: api.meta });
  const categories = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const list = useQuery({
    queryKey: ["transactions", filters, params],
    queryFn: () => api.transactions(filters, params),
    placeholderData: keepPreviousData,
  });
  const { set, reset, pendingId } = useCategoryChange();

  const hasFilters = LIST_KEYS.some((k) => params[k]);
  const clear = useCallback(() => update(Object.fromEntries(LIST_KEYS.map((k) => [k, undefined]))), [update]);

  // A correction can empty the last page (the row leaves the filter): step back to the new last page.
  const data = list.data;
  useEffect(() => {
    if (data && data.items.length === 0 && data.total > 0 && data.page > data.pages) update({ page: String(data.pages) }, { replace: true });
  }, [data, update]);

  const accountName = filters.account ? meta.data?.account_details.find((a) => a.id === filters.account)?.name ?? filters.account : "All accounts";
  const scope = [periodLabel(filters.from, filters.to), accountName, params.category].filter(Boolean).join(" · ");
  useTitle(`Transactions · ${scope}`);

  return (
    <main className="mx-auto max-w-[1440px] px-5 py-7 lg:px-8">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.16em] text-blue-600">
            <span className="size-1.5 rounded-full bg-blue-600" /> Ledger
          </div>
          <h1 className="font-heading text-3xl font-bold tracking-[-0.04em] text-slate-950">
            Transactions<span className="text-blue-600">.</span>
          </h1>
          <p className="mt-2 text-sm text-slate-500">{scope}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {data && (
            <>
              <span className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs text-slate-600">
                <strong className="text-slate-900">{data.total}</strong> transactions
              </span>
              {data.money_in > 0 && (
                <span className="tabular rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 font-mono text-xs text-emerald-700">+{formatPaise(data.money_in)} in</span>
              )}
              {data.money_out > 0 && (
                <span className="tabular rounded-full border border-slate-200 bg-white px-3 py-1 font-mono text-xs text-slate-700">−{formatPaise(data.money_out)} out</span>
              )}
            </>
          )}
          <Link to={`/${linkWith(filters)}`} className="ml-2 inline-flex items-center gap-1 text-xs font-bold text-blue-600 hover:text-blue-700">
            <ArrowLeft size={13} /> Dashboard
          </Link>
        </div>
      </div>

      {list.isError && !data ? (
        <MessageState kind="error" detail={list.error.message} onAction={() => list.refetch()} />
      ) : (
        <Card className="overflow-hidden">
          <Toolbar params={params} categories={categories.data ?? []} onChange={update} onClear={clear} hasFilters={hasFilters} />
          {!data ? (
            <div className="space-y-2 p-5" aria-busy="true" aria-label="Loading">
              {Array.from({ length: 10 }, (_, i) => (
                <div key={i} className="h-10 animate-pulse rounded-lg bg-slate-100" />
              ))}
            </div>
          ) : data.total === 0 ? (
            <div role="status" className="flex flex-col items-center px-6 py-16 text-center">
              <div className="mb-3 flex size-11 items-center justify-center rounded-2xl bg-slate-100 text-slate-500">
                <Inbox size={18} />
              </div>
              <p className="font-semibold text-slate-800">No transactions match</p>
              <p className="mt-1 text-sm text-slate-500">Try another search, or widen the period or account in the header.</p>
              {hasFilters && (
                <button type="button" onClick={clear} className="mt-4 rounded-lg bg-slate-950 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800">
                  Clear filters
                </button>
              )}
            </div>
          ) : (
            <div className={list.isFetching && list.isPlaceholderData ? "opacity-60 transition-opacity" : ""}>
              <TransactionTable
                rows={data.items}
                params={params}
                categories={categories.data ?? []}
                accounts={meta.data?.account_details ?? []}
                pendingId={pendingId}
                onSort={({ sort, order }) => update({ sort, order })}
                onChangeCategory={(txn, category) => set.mutate({ txn, category })}
                onResetCategory={(txn) => reset.mutate(txn)}
              />
              <Pager data={data} onPage={(p) => update({ page: String(p) })} onPageSize={(n) => update({ page_size: String(n) })} />
            </div>
          )}
        </Card>
      )}
    </main>
  );
}
