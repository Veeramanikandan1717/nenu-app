import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, SlidersHorizontal, Wallet } from "lucide-react";
import { useCallback, useState } from "react";
import { NavLink, useLocation } from "react-router";
import { toast } from "sonner";
import { api } from "../../api/client";
import { formatLoadTime } from "../../lib/format";
import { linkWith, useFilters } from "../../state/filters";
import { Select } from "../ui/Select";
import { LoadPanel } from "./LoadPanel";
import { PeriodSelect } from "./PeriodSelect";

export function Header() {
  const { filters, update } = useFilters();
  const location = useLocation();
  const queryClient = useQueryClient();
  const meta = useQuery({ queryKey: ["meta"], queryFn: api.meta });
  const [panel, setPanel] = useState(false);
  const closePanel = useCallback(() => setPanel(false), []);

  const reload = useMutation({
    mutationFn: api.reload,
    onMutate: () => toast.loading("Re-importing both files…", { id: "reload" }),
    onSuccess: (run) => {
      queryClient.invalidateQueries();
      const s = run.stats;
      const changed = s ? s.inserted + s.updated : 0;
      toast.success(`Reloaded: ${s?.transactions ?? 0} transactions, ${changed} changed`, {
        id: "reload",
        description: run.warnings.length ? `${run.warnings.length} notes from the import` : undefined,
      });
    },
    onError: (err: Error) => toast.error(`Reload failed: ${err.message}`, { id: "reload" }),
  });

  const lastLoad = meta.data?.last_import;
  const tab = (active: boolean) =>
    `rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${active ? "bg-white text-slate-950 shadow-sm" : "text-slate-500 hover:text-slate-800"}`;
  const shared = linkWith(filters);

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/90 bg-white/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center gap-4 px-5 py-3.5 lg:px-8">
        <NavLink to={`/${shared}`} className="mr-3 flex items-center gap-3 text-slate-950">
          <span className="flex size-9 items-center justify-center rounded-xl bg-slate-950 text-white shadow-sm">
            <Wallet size={18} />
          </span>
          <span className="font-heading text-base font-bold tracking-tight">Money dashboard</span>
        </NavLink>

        <nav aria-label="Main" className="flex rounded-xl bg-slate-100 p-1">
          <NavLink to={`/${shared}`} end className={({ isActive }) => tab(isActive)}>
            Dashboard
          </NavLink>
          <NavLink to={`/transactions${shared}`} className={({ isActive }) => tab(isActive || location.pathname.startsWith("/transactions"))}>
            Transactions
            {meta.data && <span className="ml-1.5 font-mono text-[10px] text-slate-400">{meta.data.transaction_count}</span>}
          </NavLink>
        </nav>

        <div className="ml-auto flex flex-wrap items-center gap-2">
          <SlidersHorizontal size={15} className="text-slate-400" aria-hidden />
          <Select aria-label="Account" value={filters.account ?? ""} onChange={(e) => update({ account: e.target.value || undefined })} className="min-w-44">
            <option value="">All accounts</option>
            {(meta.data?.account_details ?? []).map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </Select>
          {meta.data?.first_month && meta.data.last_month && (
            <PeriodSelect
              first={meta.data.first_month}
              last={meta.data.last_month}
              from={filters.from}
              to={filters.to}
              onChange={(from, to) => update({ from, to })}
            />
          )}
          {lastLoad?.finished_at && (
            <button
              type="button"
              onClick={() => setPanel(true)}
              title="What the last load did to each file"
              className="ml-2 inline-flex items-center gap-1.5 rounded-md px-1.5 py-1 text-[11px] text-slate-500 underline-offset-2 hover:bg-slate-100 hover:text-slate-800 hover:underline"
            >
              <span className={`size-1.5 rounded-full ${lastLoad.status === "ok" ? "bg-emerald-500" : "bg-rose-500"}`} />
              <span className="hidden md:inline">Last load: {formatLoadTime(lastLoad.finished_at)}</span>
              <span className="md:hidden">Load details</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => reload.mutate()}
            disabled={reload.isPending}
            className="ml-1 inline-flex h-9 items-center gap-2 rounded-lg bg-slate-950 px-3.5 text-xs font-semibold text-white transition-colors hover:bg-slate-800 disabled:opacity-60"
          >
            <RefreshCw size={14} className={reload.isPending ? "animate-spin" : ""} />
            Reload
          </button>
        </div>
      </div>
      <LoadPanel open={panel} onClose={closePanel} onReload={() => reload.mutate()} reloading={reload.isPending} />
    </header>
  );
}
