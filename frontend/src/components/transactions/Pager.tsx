import { ChevronLeft, ChevronRight } from "lucide-react";
import type { TransactionPage } from "../../api/types";
import { PAGE_SIZES } from "../../state/filters";
import { Select } from "../ui/Select";

export function Pager({ data, onPage, onPageSize }: { data: TransactionPage; onPage: (p: number) => void; onPageSize: (n: number) => void }) {
  const first = data.total === 0 ? 0 : (data.page - 1) * data.page_size + 1;
  const last = Math.min(data.total, data.page * data.page_size);
  const btn = "rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 shadow-sm transition-colors hover:border-slate-300 hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-40";
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 text-xs text-slate-500">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
      <span className="flex items-center gap-1.5">
        <span className="size-2 rounded-full bg-blue-600" aria-hidden />A category you changed. The change stays after the next load.
      </span>
      <label className="flex items-center gap-2">
        Rows per page
        <Select value={String(data.page_size)} onChange={(e) => onPageSize(Number(e.target.value))} className="w-20">
          {PAGE_SIZES.map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </Select>
      </label>
      </div>
      <div className="flex items-center gap-3">
        <span className="tabular" aria-live="polite">
          <strong className="text-slate-800">
            {first}–{last}
          </strong>{" "}
          of <strong className="text-slate-800">{data.total}</strong> · page {data.page} of {data.pages}
        </span>
        <button type="button" className={btn} onClick={() => onPage(data.page - 1)} disabled={data.page <= 1} aria-label="Previous page">
          <ChevronLeft size={15} />
        </button>
        <button type="button" className={btn} onClick={() => onPage(data.page + 1)} disabled={data.page >= data.pages} aria-label="Next page">
          <ChevronRight size={15} />
        </button>
      </div>
    </div>
  );
}
