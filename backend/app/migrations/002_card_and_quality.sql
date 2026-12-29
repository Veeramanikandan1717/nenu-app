-- 002 (M2): card import, source values next to normalised ones, quality status, file hashes.

CREATE TABLE IF NOT EXISTS accounts (
    id           TEXT PRIMARY KEY,            -- 'bank' | 'card' (= transactions.account)
    name         TEXT NOT NULL,
    type         TEXT NOT NULL CHECK (type IN ('bank', 'credit_card')),
    institution  TEXT,
    last4        TEXT,                         -- card metadata only; never a full number
    currency     TEXT NOT NULL DEFAULT 'INR'
);
INSERT OR IGNORE INTO accounts (id, name, type) VALUES ('bank', 'Bank account', 'bank');
INSERT OR IGNORE INTO accounts (id, name, type) VALUES ('card', 'Credit card', 'credit_card');

ALTER TABLE transactions ADD COLUMN source_type    TEXT;   -- 'bank_csv' | 'card_json'
ALTER TABLE transactions ADD COLUMN source_kind    TEXT;   -- bank channel (UPI, POS, NEFT, ...) or card type (charge, refund, payment, fee)
ALTER TABLE transactions ADD COLUMN value_date     TEXT;   -- bank Value Date, YYYY-MM-DD
ALTER TABLE transactions ADD COLUMN posted_at      TEXT;   -- card timestamp exactly as given, with offset
ALTER TABLE transactions ADD COLUMN merchant       TEXT;   -- cleaned name, e.g. 'Tea Point'
ALTER TABLE transactions ADD COLUMN original_label TEXT;   -- card company's label, may be NULL
ALTER TABLE transactions ADD COLUMN quality        TEXT NOT NULL DEFAULT 'ok'
    CHECK (quality IN ('ok', 'fixed', 'needs_review'));
ALTER TABLE transactions ADD COLUMN linked_id      TEXT;   -- other side of a card bill payment / failed payment

CREATE INDEX IF NOT EXISTS idx_transactions_kind     ON transactions(kind, month);
CREATE INDEX IF NOT EXISTS idx_transactions_merchant ON transactions(merchant);

ALTER TABLE import_runs ADD COLUMN file_hashes TEXT;       -- JSON {file name: sha256}
