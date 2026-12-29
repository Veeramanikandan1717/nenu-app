-- 003 (M3): categories, automatic category per row, user corrections and their history.

CREATE TABLE IF NOT EXISTS categories (
    name           TEXT PRIMARY KEY,
    grp            TEXT NOT NULL CHECK (grp IN ('income', 'spending', 'not_counted')),
    kind           TEXT NOT NULL CHECK (kind IN ('income', 'expense', 'transfer', 'investment', 'excluded')),
    money_in_only  INTEGER NOT NULL DEFAULT 0,
    sort_order     INTEGER NOT NULL
);  -- rows are kept in step with app/categorize/categories.py at startup

ALTER TABLE transactions ADD COLUMN auto_category   TEXT;  -- chosen by the rules on every load
ALTER TABLE transactions ADD COLUMN category_source TEXT;  -- why, e.g. 'merchant: Tea Point'

-- The user's choice. Separate from transactions, so a reload can never touch it.
CREATE TABLE IF NOT EXISTS category_overrides (
    transaction_id  TEXT PRIMARY KEY REFERENCES transactions(id),
    category        TEXT NOT NULL REFERENCES categories(name),
    updated_at      TEXT NOT NULL
);

-- Every change, for "changed by you · was Eating out" and audit.
CREATE TABLE IF NOT EXISTS category_changes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id  TEXT NOT NULL REFERENCES transactions(id),
    action          TEXT NOT NULL CHECK (action IN ('set', 'reset')),
    old_category    TEXT NOT NULL,
    new_category    TEXT NOT NULL,
    changed_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_category_changes_txn ON category_changes(transaction_id, id);

-- What every read query uses: the effective category (user's choice, else automatic)
-- and the kind that category implies.
DROP VIEW IF EXISTS v_transactions;
CREATE VIEW v_transactions AS
SELECT
    t.id, t.account, t.txn_date, t.month, t.description, t.merchant, t.amount,
    t.source_type, t.source_kind, t.value_date, t.posted_at, t.original_label,
    t.quality, t.notes, t.linked_id, t.raw,
    t.kind                                   AS auto_kind,
    t.auto_category,
    t.category_source,
    COALESCE(o.category, t.auto_category)    AS category,
    COALESCE(c.kind, t.kind)                 AS kind,
    c.grp                                    AS category_group,
    (o.category IS NOT NULL)                 AS user_changed,
    o.updated_at                             AS user_changed_at
FROM transactions t
LEFT JOIN category_overrides o ON o.transaction_id = t.id
LEFT JOIN categories c ON c.name = COALESCE(o.category, t.auto_category);
