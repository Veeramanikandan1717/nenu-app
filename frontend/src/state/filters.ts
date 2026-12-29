import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router";
import type { Account, Filters, ListParams, SortKey } from "../api/types";

/**
 * Filters live in the URL (?account=card&from=2026-01&to=2026-03), so a view can be
 * shared, reloaded, and the back button returns to the previous view.
 */
export function useFilters() {
  const [params, setParams] = useSearchParams();

  const filters: Filters = useMemo(() => {
    const account = params.get("account");
    return {
      account: account === "bank" || account === "card" ? (account as Account) : undefined,
      from: params.get("from") ?? undefined,
      to: params.get("to") ?? undefined,
    };
  }, [params]);

  /**
   * Change some URL params. Any change except to `page` itself goes back to page 1,
   * so a new filter never lands on an empty page. `replace` skips a history entry
   * (used while typing in the search box).
   */
  const update = useCallback(
    (patch: Record<string, string | undefined>, opts: { replace?: boolean } = {}) => {
      setParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          for (const [k, v] of Object.entries(patch)) {
            if (v) next.set(k, v);
            else next.delete(k);
          }
          if (!("page" in patch)) next.delete("page");
          return next;
        },
        { replace: opts.replace },
      );
    },
    [setParams],
  );

  return { filters, params, update };
}

/** Query string for another screen, keeping the shared filters. */
export function linkWith(filters: Filters, extra: Record<string, string | undefined> = {}): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries({ ...filters, ...extra })) if (v) q.set(k, v);
  const s = q.toString();
  return s ? `?${s}` : "";
}

const SORTS: SortKey[] = ["date", "amount", "description", "merchant", "category", "account"];
const KINDS = ["income", "expense", "transfer", "investment", "excluded"] as const;
const QUALITIES = ["ok", "fixed", "needs_review", "issues"] as const;
export const PAGE_SIZES = [25, 50, 100] as const;

function pick<T extends string>(value: string | null, allowed: readonly T[]): T | undefined {
  return allowed.includes(value as T) ? (value as T) : undefined;
}

/** The transaction list's own params, read from the URL; anything unknown falls back to the default. */
export function readListParams(params: URLSearchParams): ListParams {
  const page = Number(params.get("page"));
  const size = Number(params.get("page_size"));
  return {
    category: params.get("category") || undefined,
    kind: pick(params.get("kind"), KINDS),
    direction: pick(params.get("direction"), ["in", "out"] as const),
    quality: pick(params.get("quality"), QUALITIES),
    changed: params.get("changed") === "true" ? "true" : undefined,
    q: params.get("q")?.trim() || undefined,
    sort: pick(params.get("sort"), SORTS) ?? "date",
    order: params.get("order") === "asc" ? "asc" : "desc",
    page: Number.isInteger(page) && page > 0 ? page : 1,
    page_size: (PAGE_SIZES as readonly number[]).includes(size) ? size : 50,
  };
}
