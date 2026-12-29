import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArrowDown, ArrowUp, ArrowUpDown, ChevronRight, Wrench } from "lucide-react";
import { Fragment, useState } from "react";
import { api } from "../../api/client";
import type { AccountInfo, CategoryInfo, ListParams, SortKey, Transaction } from "../../api/types";
import { formatDate, formatPaise } from "../../lib/format";
import { CategoryCell } from "./CategoryCell";

type SortTarget = { sort: SortKey; order: "asc" | "desc" };

function SortHeader({
  label,
  target,
  params,
  onSort,
  align = "left",
  defaultOrder = "asc",
}: {
  label: string;
  target: SortKey;
  params: ListParams;
  onSort: (t: SortTarget) => void;
  align?: "left" | "right";
  defaultOrder?: "asc" | "desc";
}) {
  const active = params.sort === target;
  const next: SortTarget = { sort: target, order: active ? (params.order === "asc" ? "desc" : "asc") : defaultOrder };
  const Icon = !active ? ArrowUpDown : params.order === "asc" ? ArrowUp : ArrowDown;
  return (
    <th scope="col" aria-sort={active ? (params.order === "asc" ? "ascending" : "descending") : "none"} className={`px-3 py-2.5 ${align === "right" ? "text-right" : "text-left"}`}>
      <button
        type="button"
        onClick={() => onSort(next)}
        className={`inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-[0.12em] transition-colors ${active ? "text-slate-900" : "text-slate-500 hover:text-slate-800"}`}
      >
        {label}
        <Icon size={11} className={active ? "" : "opacity-40"} />
      </button>
    </th>
  );
}

/** Money In and Out are one signed amount; each header sorts it the way its column reads. */
function AmountHeader({ label, order, params, onSort }: { label: string; order: "asc" | "desc"; params: ListParams; onSort: (t: SortTarget) => void }) {
  const active = params.sort === "amount" && params.order === order;
  return (
    <th scope="col" aria-sort={active ? (order === "asc" ? "ascending" : "descending") : "none"} className="px-3 py-2.5 text-right">
      <button
        type="button"
        onClick={() => onSort({ sort: "amount", order })}
        title={order === "desc" ? "Largest money in first" : "Largest money out first"}
        className={`inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-[0.12em] transition-colors ${active ? "text-slate-900" : "text-slate-500 hover:text-slate-800"}`}
      >
        {label}
        {active ? <ArrowDown size={11} /> : <ArrowUpDown size={11} className="opacity-40" />}
      </button>
    </th>
  );
}

function Tags({ txn }: { txn: Transaction }) {
  const tags: { text: string; title: string; tone: string }[] = [];
  if (txn.kind === "expense" && txn.amount > 0) {
    const back = txn.category === "Friends & family";
    tags.push({
      text: back ? "Money back" : "Refund",
      title: back ? "Money from a friend reduces spending; it is not income" : "Reduces spending in its category, in the month it posted",
      tone: "border-emerald-200 bg-emerald-50 text-emerald-700",
    });
  }
  if (txn.category_group === "not_counted") {
    tags.push({ text: "Not counted", title: "Left out of income and expenses", tone: "border-slate-200 bg-slate-50 text-slate-500" });
  }
  return (
    <>
      {tags.map((t) => (
        <span key={t.text} title={t.title} className={`rounded border px-1.5 py-px text-[10px] font-semibold ${t.tone}`}>
          {t.text}
        </span>
      ))}
    </>
  );
}

function QualityIcon({ txn }: { txn: Transaction }) {
  if (txn.quality === "ok") return null;
  const review = txn.quality === "needs_review";
  const label = `${review ? "Needs review" : "Fixed on import"}: ${txn.notes.join("; ")}`;
  return (
    <span title={label} aria-label={label} role="img" className={review ? "text-amber-600" : "text-sky-600"}>
      {review ? <AlertTriangle size={13} /> : <Wrench size={13} />}
    </span>
  );
}

function accountLabel(id: string, accounts: AccountInfo[]): string {
  const a = accounts.find((x) => x.id === id);
  if (!a) return id;
  return a.type === "credit_card" ? `Card${a.last4 ? ` ••${a.last4}` : ""}` : "Bank";
}

const SOURCE_FIELDS: [keyof Transaction, string][] = [
  ["reference", "Reference"],
  ["source_type", "Source line type"],
  ["value_date", "Value date"],
  ["posted_at", "Card timestamp"],
  ["original_label", "Card's own label"],
  ["auto_category", "Automatic category"],
  ["category_source", "Why that category"],
  ["linked_id", "Linked transaction"],
];

/** Expanded row: where the numbers came from, what the import fixed, and the category history. */
function Details({ txn }: { txn: Transaction }) {
  const detail = useQuery({ queryKey: ["transaction", txn.id, txn.category], queryFn: () => api.transaction(txn.id) });
  return (
    <div className="grid gap-6 bg-slate-50/70 px-6 py-5 text-xs md:grid-cols-3">
      <dl className="space-y-1.5">
        <dt className="mb-2 text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500">From the file</dt>
        {SOURCE_FIELDS.filter(([k]) => txn[k]).map(([k, label]) => (
          <div key={k} className="flex gap-2">
            <dt className="w-36 shrink-0 text-slate-500">{label}</dt>
            <dd className="break-all font-mono text-[11px] text-slate-800">{String(txn[k])}</dd>
          </div>
        ))}
      </dl>
      <div>
        <div className="mb-2 text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500">Import notes</div>
        {txn.notes.length === 0 ? (
          <p className="text-slate-500">Read as given; nothing to fix.</p>
        ) : (
          <ul className="list-disc space-y-1 pl-4 text-slate-700">
            {txn.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        )}
      </div>
      <div>
        <div className="mb-2 text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500">Category history</div>
        {detail.isPending && <p className="text-slate-400">Loading…</p>}
        {detail.isError && <p className="text-rose-600">Could not load the history.</p>}
        {detail.data && detail.data.history.length === 0 && <p className="text-slate-500">Never changed. Automatic: {txn.auto_category}.</p>}
        {detail.data && detail.data.history.length > 0 && (
          <ol className="space-y-1 text-slate-700">
            {detail.data.history.map((h, i) => (
              <li key={i}>
                <span className="font-mono text-[11px] text-slate-400">{new Date(h.changed_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}</span>{" "}
                {h.action === "reset" ? "Reset" : "Changed"}: {h.old_category} → {h.new_category}
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>
  );
}

export function TransactionTable({
  rows,
  params,
  categories,
  accounts,
  pendingId,
  onSort,
  onChangeCategory,
  onResetCategory,
}: {
  rows: Transaction[];
  params: ListParams;
  categories: CategoryInfo[];
  accounts: AccountInfo[];
  pendingId: string | null;
  onSort: (t: SortTarget) => void;
  onChangeCategory: (txn: Transaction, category: string) => void;
  onResetCategory: (txn: Transaction) => void;
}) {
  const [open, setOpen] = useState<string | null>(null);
  const h = { params, onSort };
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[920px] border-collapse text-sm">
        <thead className="border-b border-slate-100 bg-slate-50/60">
          <tr>
            <th scope="col" className="w-8">
              <span className="sr-only">Details</span>
            </th>
            <SortHeader label="Date" target="date" defaultOrder="desc" {...h} />
            <SortHeader label="Description" target="merchant" {...h} />
            <SortHeader label="Category" target="category" {...h} />
            <SortHeader label="Account" target="account" {...h} />
            <AmountHeader label="In" order="desc" {...h} />
            <AmountHeader label="Out" order="asc" {...h} />
          </tr>
        </thead>
        <tbody>
          {rows.map((t) => {
            const expanded = open === t.id;
            return (
              <Fragment key={t.id}>
                <tr className={`border-b border-slate-100 transition-colors hover:bg-slate-50/80 ${expanded ? "bg-slate-50/80" : ""}`}>
                  <td className="pl-3">
                    <button
                      type="button"
                      onClick={() => setOpen(expanded ? null : t.id)}
                      aria-expanded={expanded}
                      aria-label={`${expanded ? "Hide" : "Show"} details for ${t.merchant ?? t.description}`}
                      className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                    >
                      <ChevronRight size={14} className={`transition-transform ${expanded ? "rotate-90" : ""}`} />
                    </button>
                  </td>
                  <td className="tabular whitespace-nowrap px-3 py-2.5 font-mono text-[11px] text-slate-500">{formatDate(t.date)}</td>
                  <td className="max-w-[360px] px-3 py-2.5">
                    <div className="flex items-center gap-1.5">
                      <span className="truncate text-xs font-semibold text-slate-900">{t.merchant ?? t.description}</span>
                      <QualityIcon txn={t} />
                      <Tags txn={t} />
                    </div>
                    <div className="truncate font-mono text-[10px] text-slate-400" title={t.description}>
                      {t.description}
                    </div>
                  </td>
                  <td className="px-3 py-2">
                    <CategoryCell
                      txn={t}
                      categories={categories}
                      busy={pendingId === t.id}
                      onChange={(c) => onChangeCategory(t, c)}
                      onReset={() => onResetCategory(t)}
                    />
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5 text-xs text-slate-600">{accountLabel(t.account, accounts)}</td>
                  <td className="tabular whitespace-nowrap px-3 py-2.5 text-right font-mono text-xs font-semibold text-income">
                    {t.amount > 0 ? `+${formatPaise(t.amount)}` : ""}
                  </td>
                  <td className="tabular whitespace-nowrap px-3 py-2.5 pr-5 text-right font-mono text-xs font-semibold text-slate-900">
                    {t.amount < 0 ? `−${formatPaise(-t.amount)}` : ""}
                  </td>
                </tr>
                {expanded && (
                  <tr className="border-b border-slate-100">
                    <td colSpan={7} className="p-0">
                      <Details txn={t} />
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
