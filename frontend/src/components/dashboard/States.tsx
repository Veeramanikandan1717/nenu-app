import { AlertTriangle, BarChart3 } from "lucide-react";

export function LoadingState() {
  return (
    <div className="grid gap-5" aria-busy="true" aria-label="Loading">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="h-40 animate-pulse rounded-2xl bg-slate-200/70" />
        ))}
      </div>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="h-[440px] animate-pulse rounded-2xl bg-slate-200/70 lg:col-span-8" />
        <div className="h-[440px] animate-pulse rounded-2xl bg-slate-200/70 lg:col-span-4" />
      </div>
    </div>
  );
}

export function MessageState({ kind, detail, onAction }: { kind: "error" | "empty"; detail?: string; onAction: () => void }) {
  const error = kind === "error";
  return (
    <div role={error ? "alert" : "status"} className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white px-6 text-center">
      <div className={`mb-4 flex size-12 items-center justify-center rounded-2xl ${error ? "bg-rose-50 text-rose-600" : "bg-slate-100 text-slate-500"}`}>
        {error ? <AlertTriangle size={20} /> : <BarChart3 size={20} />}
      </div>
      <h2 className="font-heading text-xl font-semibold text-slate-900">{error ? "Could not reach the server" : "No transactions match these filters"}</h2>
      <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">
        {error ? `We couldn't load your money data${detail ? ` (${detail})` : ""}. Check that the app is running and try again.` : "Try a longer period or a different account."}
      </p>
      <button type="button" onClick={onAction} className="mt-5 rounded-lg bg-slate-950 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-slate-800">
        {error ? "Try again" : "Clear all filters"}
      </button>
    </div>
  );
}
