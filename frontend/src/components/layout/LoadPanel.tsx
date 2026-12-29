import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, FileText, RefreshCw, X, XCircle } from "lucide-react";
import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router";
import { api } from "../../api/client";
import type { Account, ImportRun, SourceSummary } from "../../api/types";
import { formatLoadTime } from "../../lib/format";

const FILE_LABEL: Record<Account, string> = { bank: "Bank statement", card: "Credit card export" };

function duration(run: ImportRun): string | null {
  if (!run.finished_at) return null;
  const ms = new Date(run.finished_at).getTime() - new Date(run.started_at).getTime();
  return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`;
}

function Stat({ label, value, tone }: { label: string; value: number; tone?: "warn" | "fix" }) {
  const color = tone === "warn" && value > 0 ? "text-amber-700" : tone === "fix" && value > 0 ? "text-sky-700" : "text-slate-900";
  return (
    <div className="rounded-lg bg-slate-50 px-3 py-2">
      <div className={`tabular font-mono text-sm font-semibold ${color}`}>{value}</div>
      <div className="text-[10px] text-slate-500">{label}</div>
    </div>
  );
}

function FileCard({ account, src, run, onNavigate }: { account: Account; src: SourceSummary; run: ImportRun; onNavigate: () => void }) {
  const checks = run.checks[account] ?? [];
  const warnings = run.warnings.filter((w) => w.source === account);
  const repaired = src.quality.fixed + src.quality.needs_review;
  return (
    <section className="rounded-xl border border-slate-200 p-4">
      <div className="mb-3 flex items-start gap-2.5">
        <FileText size={16} className="mt-0.5 text-slate-400" />
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-slate-900">{FILE_LABEL[account]}</h3>
          <p className="truncate font-mono text-[10px] text-slate-500" title={`SHA-256 ${src.sha256}`}>
            {src.file} · sha256 {src.sha256.slice(0, 12)}…
          </p>
        </div>
      </div>
      <div className="grid grid-cols-3 gap-2">
        <Stat label="rows read" value={src.rows_read} />
        <Stat label="kept" value={src.kept} />
        <Stat label="duplicates dropped" value={src.duplicates} tone="fix" />
        <Stat label="skipped" value={src.skipped} />
        <Stat label="fixed" value={src.quality.fixed} tone="fix" />
        <Stat label="need review" value={src.quality.needs_review} tone="warn" />
      </div>
      {account === "bank" && src.skipped > 0 && <p className="mt-2 text-[11px] text-slate-500">Skipped = the TOTAL footer row, used as a check below.</p>}

      {checks.length > 0 && (
        <ul className="mt-3 space-y-1.5">
          {checks.map((c) => (
            <li key={c.label} className="flex gap-2 text-xs">
              {c.ok ? <CheckCircle2 size={14} className="mt-px shrink-0 text-emerald-600" /> : <XCircle size={14} className="mt-px shrink-0 text-rose-600" />}
              <span>
                <span className="font-medium text-slate-800">{c.label}</span>
                <span className="block text-[11px] text-slate-500">{c.detail}</span>
              </span>
            </li>
          ))}
        </ul>
      )}

      {warnings.length > 0 && (
        <div className="mt-3 border-t border-slate-100 pt-3">
          <div className="mb-1.5 text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500">What the import changed</div>
          <ul className="space-y-1">
            {warnings.map((w, i) => (
              <li key={i} className="text-xs text-slate-700">
                <span className="mr-1.5 font-mono text-[10px] text-slate-400">{w.line != null ? `${account === "card" ? "entry" : "line"} ${w.line}` : "file"}</span>
                {w.message}
              </li>
            ))}
          </ul>
        </div>
      )}
      {repaired > 0 && (
        <Link to={`/transactions?account=${account}&quality=issues`} onClick={onNavigate} className="mt-3 inline-block text-xs font-bold text-blue-600 hover:text-blue-700">
          See the {repaired} repaired {repaired === 1 ? "row" : "rows"} →
        </Link>
      )}
    </section>
  );
}

/** Slide-over with what the last load did to each file, its cross-checks, and earlier loads. */
export function LoadPanel({ open, onClose, onReload, reloading }: { open: boolean; onClose: () => void; onReload: () => void; reloading: boolean }) {
  const runs = useQuery({ queryKey: ["imports"], queryFn: () => api.imports(10), enabled: open });
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  const latest = runs.data?.[0];
  const earlier = runs.data?.slice(1) ?? [];

  // Portal to <body>: the sticky header's backdrop blur would otherwise trap a fixed panel inside it.
  return createPortal(
    <div className="fixed inset-0 z-50">
      <div className="absolute inset-0 bg-slate-950/20 backdrop-blur-[1px]" onClick={onClose} aria-hidden />
      <aside role="dialog" aria-modal="true" aria-labelledby="load-panel-title" className="absolute inset-y-0 right-0 flex w-full max-w-md flex-col bg-white shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-slate-100 px-6 py-5">
          <div>
            <h2 id="load-panel-title" className="font-heading text-lg font-bold text-slate-950">
              Data loads
            </h2>
            <p className="mt-1 text-xs leading-5 text-slate-500">The backend reads both files when it starts and on Reload. Loading the same files again changes no number.</p>
          </div>
          <button ref={closeRef} type="button" onClick={onClose} aria-label="Close" className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700">
            <X size={16} />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto px-6 py-5">
          {runs.isPending && <div className="h-64 animate-pulse rounded-xl bg-slate-100" />}
          {runs.isError && <p className="text-sm text-rose-600">Could not load the history: {runs.error.message}</p>}
          {runs.data && runs.data.length === 0 && <p className="text-sm text-slate-500">No loads yet.</p>}

          {latest && (
            <>
              <section>
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className={`rounded-full px-2 py-0.5 font-semibold ${latest.status === "ok" ? "bg-emerald-50 text-emerald-700" : latest.status === "failed" ? "bg-rose-50 text-rose-700" : "bg-slate-100 text-slate-600"}`}>
                    {latest.status === "ok" ? "Loaded" : latest.status === "failed" ? "Failed" : "Running"}
                  </span>
                  <span className="text-slate-600">{formatLoadTime(latest.finished_at ?? latest.started_at)}</span>
                  {duration(latest) && <span className="text-slate-400">· took {duration(latest)}</span>}
                  <span className="text-slate-400">· run #{latest.id}</span>
                </div>
                {latest.error && <p className="mt-2 rounded-lg bg-rose-50 p-3 font-mono text-[11px] text-rose-700">{latest.error}</p>}
                {latest.stats && (
                  <p className="mt-2 text-sm text-slate-700">
                    <strong>{latest.stats.transactions}</strong> transactions stored: <strong>{latest.stats.inserted}</strong> new, <strong>{latest.stats.updated}</strong> updated,{" "}
                    <strong>{latest.stats.unchanged}</strong> unchanged.
                  </p>
                )}
              </section>
              {(["bank", "card"] as const).map((a) => {
                const src = latest.stats?.sources[a];
                return src ? <FileCard key={a} account={a} src={src} run={latest} onNavigate={onClose} /> : null;
              })}
            </>
          )}

          {earlier.length > 0 && (
            <section>
              <h3 className="mb-2 text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500">Earlier loads</h3>
              <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200">
                {earlier.map((r) => (
                  <li key={r.id} className="flex items-center justify-between gap-3 px-3 py-2 text-xs">
                    <span className="flex items-center gap-2 text-slate-700">
                      <span className={`size-1.5 rounded-full ${r.status === "ok" ? "bg-emerald-500" : r.status === "failed" ? "bg-rose-500" : "bg-slate-400"}`} />
                      {formatLoadTime(r.finished_at ?? r.started_at)}
                      <span className="text-slate-400">#{r.id}</span>
                    </span>
                    <span className="tabular font-mono text-[11px] text-slate-500" title={r.error ?? undefined}>
                      {r.stats ? `${r.stats.inserted} new · ${r.stats.updated} updated · ${r.stats.unchanged} same` : r.status}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <div className="border-t border-slate-100 px-6 py-4">
          <button
            type="button"
            onClick={onReload}
            disabled={reloading}
            className="inline-flex h-9 w-full items-center justify-center gap-2 rounded-lg bg-slate-950 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <RefreshCw size={14} className={reloading ? "animate-spin" : ""} /> Load the files again
          </button>
        </div>
      </aside>
    </div>,
    document.body,
  );
}
