import { useMemo } from "react";
import { longMonth, periodLabel } from "../../lib/format";
import { monthsBetween, presets } from "../../lib/period";
import { Select } from "../ui/Select";

interface Props {
  first: string;
  last: string;
  from?: string;
  to?: string;
  onChange: (from: string | undefined, to: string | undefined) => void;
}

/** Presets or a single month. "All data" clears the URL params. */
export function PeriodSelect({ first, last, from, to, onChange }: Props) {
  const list = useMemo(() => presets(first, last), [first, last]);
  const months = useMemo(() => monthsBetween(first, last), [first, last]);
  const f = from ?? first;
  const t = to ?? last;

  const preset = list.find((p) => p.from === f && p.to === t);
  // A range from an older link that is not in the list is still shown, so the select never goes blank.
  const value = preset ? preset.id : f === t ? `m:${f}` : "other";

  function choose(v: string) {
    if (v === "all") return onChange(undefined, undefined);
    if (v.startsWith("m:")) return onChange(v.slice(2), v.slice(2));
    const p = list.find((x) => x.id === v);
    if (p) onChange(p.from, p.to);
  }

  return (
    <Select aria-label="Period" value={value} onChange={(e) => choose(e.target.value)} className="min-w-44">
      {value === "other" && (
        <option value="other" disabled>
          {periodLabel(f, t)}
        </option>
      )}
      {list.map((p) => (
        <option key={p.id} value={p.id}>
          {p.label}
          {p.id === "all" ? ` · ${longMonth(first)} – ${longMonth(last)}` : ""}
        </option>
      ))}
      <optgroup label="Single month">
        {months.map((m) => (
          <option key={m} value={`m:${m}`}>
            {longMonth(m)}
          </option>
        ))}
      </optgroup>
    </Select>
  );
}
