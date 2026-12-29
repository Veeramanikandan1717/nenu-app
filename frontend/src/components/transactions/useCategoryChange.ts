import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api } from "../../api/client";
import type { Transaction } from "../../api/types";

/**
 * Change or reset a transaction's category. Every view is refreshed afterwards
 * (the dashboard totals move too); the server's data version changes, so its
 * caches can't serve the old numbers.
 */
export function useCategoryChange() {
  const queryClient = useQueryClient();

  const done = () => queryClient.invalidateQueries();

  const set = useMutation({
    mutationFn: ({ txn, category }: { txn: Transaction; category: string }) => api.setCategory(txn.id, category),
    onSuccess: (updated, { txn }) => {
      done();
      const label = updated.merchant ?? updated.description;
      if (!updated.user_changed) {
        toast.success(`${label}: back to ${updated.category}`);
        return;
      }
      toast.success(`${label}: ${txn.category} → ${updated.category}`, {
        description: "Kept across reloads.",
        action: { label: "Undo", onClick: () => set.mutate({ txn: updated, category: txn.category }) },
      });
    },
    onError: (err: Error) => toast.error(`Could not change the category: ${err.message}`),
  });

  const reset = useMutation({
    mutationFn: (txn: Transaction) => api.resetCategory(txn.id),
    onSuccess: (updated) => {
      done();
      toast.success(`${updated.merchant ?? updated.description}: back to ${updated.category}`);
    },
    onError: (err: Error) => toast.error(`Could not reset the category: ${err.message}`),
  });

  return { set, reset, pendingId: (set.isPending && set.variables?.txn.id) || (reset.isPending && reset.variables?.id) || null };
}
