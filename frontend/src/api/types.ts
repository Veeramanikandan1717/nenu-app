// Shapes returned by the backend. All money is integer paise (₹1.00 = 100).

export type Account = "bank" | "card";

export interface MonthPoint {
  month: string; // YYYY-MM
  income: number;
  expenses: number;
  net: number;
}

export interface ImportWarning {
  source: string;
  line: number | null;
  message: string;
}

export interface SourceSummary {
  file: string;
  sha256: string;
  rows_read: number;
  kept: number;
  duplicates: number;
  skipped: number;
  quality: { ok: number; fixed: number; needs_review: number };
}

export interface RunCheck {
  label: string;
  ok: boolean;
  detail: string;
}

export interface ImportRun {
  id: number;
  started_at: string;
  finished_at: string | null;
  status: "running" | "ok" | "failed";
  stats: {
    inserted: number;
    updated: number;
    unchanged: number;
    transactions: number;
    data_version: number;
    sources: Partial<Record<Account, SourceSummary>>;
  } | null;
  warnings: ImportWarning[];
  file_hashes: Record<string, string> | null;
  checks: Partial<Record<Account, RunCheck[]>>;
  error: string | null;
}

export interface AccountInfo {
  id: Account;
  name: string;
  type: string;
  last4: string | null;
}

export interface Meta {
  accounts: Account[];
  account_details: AccountInfo[];
  first_month: string | null;
  last_month: string | null;
  transaction_count: number;
  data_version: number;
  last_import: ImportRun | null;
}

export interface Totals {
  income: number;
  expenses: number;
  expenses_gross: number;
  refunds: number;
  invested: number;
  net: number;
  transaction_count: number;
}

export interface Dashboard {
  currency: "INR";
  unit: "paise";
  period: { from: string; to: string; months: number } | null;
  totals: Totals;
  previous: { from: string; to: string; complete: boolean; income: number; expenses: number; net: number } | null;
  monthly: MonthPoint[];
  accounts: { account: Account; name: string; type: string; last4: string | null; expenses: number; expense_count: number }[];
  categories: { category: string; expenses: number; count: number }[];
  top_merchants: { merchant: string; count: number; expenses: number }[];
  not_counted: {
    card_bill_payments: number;
    bank_bill_payments: number;
    card_payments_received: number;
    own_transfers_out: number;
    own_transfers_in: number;
    investments: number;
    failed_payments: number;
    failed_amount: number;
  };
}

/** Filters shared by every screen; they live in the URL. */
export interface Filters {
  account?: Account;
  from?: string;
  to?: string;
}

export type Kind = "income" | "expense" | "transfer" | "investment" | "excluded";
export type Quality = "ok" | "fixed" | "needs_review";
export type CategoryGroup = "income" | "spending" | "not_counted";

export interface CategoryInfo {
  name: string;
  group: CategoryGroup;
  kind: Kind;
  money_in_only: boolean;
  count: number;
}

export interface Transaction {
  id: string;
  account: Account;
  date: string; // YYYY-MM-DD
  month: string;
  description: string;
  merchant: string | null;
  reference: string;
  amount: number; // signed paise, + in / - out
  kind: Kind;
  category: string;
  category_group: CategoryGroup | null;
  auto_category: string | null;
  auto_kind: Kind;
  category_source: string | null;
  user_changed: boolean;
  user_changed_at: string | null;
  quality: Quality;
  notes: string[];
  source_type: string | null;
  source_kind: string | null;
  value_date: string | null;
  posted_at: string | null;
  original_label: string | null;
  linked_id: string | null;
}

export interface TransactionDetail extends Transaction {
  raw: Record<string, unknown>;
  history: { action: "set" | "reset"; old_category: string | null; new_category: string | null; changed_at: string }[];
}

export type SortKey = "date" | "amount" | "description" | "merchant" | "category" | "account";

/** List-only filters and paging, on top of the shared Filters. All live in the URL. */
export interface ListParams {
  category?: string;
  kind?: Kind;
  direction?: "in" | "out";
  quality?: "ok" | "fixed" | "needs_review" | "issues";
  changed?: "true";
  q?: string;
  sort: SortKey;
  order: "asc" | "desc";
  page: number;
  page_size: number;
}

export interface TransactionPage {
  items: Transaction[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
  money_in: number;
  money_out: number;
  sort: SortKey;
  order: "asc" | "desc";
}
