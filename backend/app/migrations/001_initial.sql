-- 001: first schema (M1 + caching). Applied by app/db.py; never edit after release, add a new file.
-- One row per real transaction, from either file.
-- Money is stored as signed integer paise: positive = money in, negative = money out.
CREATE TABLE IF NOT EXISTS transactions (
    id            TEXT PRIMARY KEY,          -- 'bank:<Ref No>' or 'card:<id>' — stable across reloads
    account       TEXT NOT NULL CHECK (account IN ('bank', 'card')),
    txn_date      TEXT NOT NULL,             -- YYYY-MM-DD, Indian time
    month         TEXT NOT NULL,             -- YYYY-MM, for grouping
    description   TEXT NOT NULL,             -- text as it appears in the file
    amount        INTEGER NOT NULL,          -- signed paise
    kind          TEXT NOT NULL CHECK (kind IN ('income', 'expense', 'transfer', 'investment', 'excluded')),
    raw           TEXT NOT NULL,             -- original row as JSON, for audit
    notes         TEXT,                      -- what the importer had to fix, as JSON list
    first_run_id  INTEGER NOT NULL REFERENCES import_runs(id),
    last_run_id   INTEGER NOT NULL REFERENCES import_runs(id)
);

CREATE INDEX IF NOT EXISTS idx_transactions_month   ON transactions(month);
CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account, month);

-- Small key/value table. 'data_version' goes up whenever stored data changes;
-- every cache key and ETag includes it (see app/cache.py).
CREATE TABLE IF NOT EXISTS app_state (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);
INSERT OR IGNORE INTO app_state (key, value) VALUES ('data_version', '0');

-- One row per load of the files.
CREATE TABLE IF NOT EXISTS import_runs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at   TEXT NOT NULL,
    finished_at  TEXT,
    status       TEXT NOT NULL CHECK (status IN ('running', 'ok', 'failed')),
    stats        TEXT,                       -- JSON: rows read, inserted, updated, duplicates, ...
    warnings     TEXT,                       -- JSON list of {source, line, message}
    error        TEXT
);
