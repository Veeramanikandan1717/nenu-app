import { Info } from "lucide-react";
import type { Dashboard } from "../../api/types";
import { formatPaiseWhole } from "../../lib/format";

/** Explains the money that moved but is not income or expense — with the real numbers. */
export function MoneyNotCounted({ nc }: { nc: Dashboard["not_counted"] }) {
  const parts: string[] = [];
  if (nc.card_bill_payments) parts.push(`card bill payments ${formatPaiseWhole(nc.card_bill_payments)}`);
  if (nc.own_transfers_out || nc.own_transfers_in)
    parts.push(`own-account transfers (${formatPaiseWhole(nc.own_transfers_out)} out, ${formatPaiseWhole(nc.own_transfers_in)} in)`);
  if (nc.investments) parts.push(`investments ${formatPaiseWhole(nc.investments)}`);
  if (nc.failed_payments) parts.push(`${nc.failed_payments} failed payment${nc.failed_payments > 1 ? "s" : ""} (${formatPaiseWhole(nc.failed_amount)}, reversed)`);
  if (parts.length === 0) return null;

  return (
    <div className="flex items-start gap-3 rounded-2xl border border-blue-100 bg-blue-50/60 p-5">
      <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-white text-blue-600 shadow-sm">
        <Info size={15} />
      </span>
      <div>
        <p className="text-xs font-bold text-slate-800">Money not counted</p>
        <p className="mt-1 max-w-3xl text-xs leading-5 text-slate-600">
          {parts.join(", ").replace(/^./, (c) => c.toUpperCase())} are not counted as income or expenses. Card purchases are counted when you
          use the card, so paying the bill again would count them twice.
        </p>
      </div>
    </div>
  );
}
