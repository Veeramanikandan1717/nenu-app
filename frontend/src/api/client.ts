import type { CategoryInfo, Dashboard, Filters, ImportRun, ListParams, Meta, TransactionDetail, TransactionPage } from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

function query(params: Record<string, string | number | undefined>): string {
  const q = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) if (value !== undefined && value !== "") q.set(key, String(value));
  const s = q.toString();
  return s ? `?${s}` : "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError(0, "Could not reach the server");
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  meta: () => request<Meta>("/api/meta"),
  dashboard: (f: Filters) => request<Dashboard>(`/api/dashboard${query({ ...f })}`),
  reload: () => request<ImportRun>("/api/imports", { method: "POST" }),
  imports: (limit = 10) => request<ImportRun[]>(`/api/imports?limit=${limit}`),
  categories: () => request<CategoryInfo[]>("/api/categories"),
  transactions: (f: Filters, p: ListParams) => request<TransactionPage>(`/api/transactions${query({ ...f, ...p })}`),
  transaction: (id: string) => request<TransactionDetail>(`/api/transactions/${encodeURIComponent(id)}`),
  setCategory: (id: string, category: string) =>
    request<TransactionDetail>(`/api/transactions/${encodeURIComponent(id)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ category }),
    }),
  resetCategory: (id: string) =>
    request<TransactionDetail>(`/api/transactions/${encodeURIComponent(id)}/category`, { method: "DELETE" }),
};
