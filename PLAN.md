# Money Dashboard — Build Plan & Tracker

Living document. Update the milestone status, the change log and the deviation log as work happens.
Brief: `ASSIGNMENT-money-dashboard.pdf` (Nenu take-home). Repo: https://github.com/Veeramanikandan1717/nenu-app

**Status legend:** ⬜ not started · 🟨 in progress · ✅ done · ⏸ blocked

---

## 1. Goal

A full-stack app that imports a bank CSV and a credit card JSON (Dec 2025 – Nov 2026, one made-up person), stores them, categorises every transaction, and shows a dashboard: income/expenses per month, expenses by category, period and account filters, a searchable transaction list, click-through from month/category to transactions, user category corrections that survive reloads.

### Hard requirements from the brief (acceptance checklist)

| # | Requirement | Where it is met | Status |
|---|---|---|---|
| R1 | One command from a clean clone starts the whole app | `docker compose up` (+ `npm start`) | ✅ (re-verified M6 from a clean copy: Docker, `npm start`, `npm test`) |
| R2 | Backend loads both files and stores them; frontend never reads files | `backend/app/importers`, SQLite | ✅ (M2) |
| R3 | Loading the files a second time changes no number | stable ids + upsert, `test_reload_idempotent.py` | ✅ both files, incl. concurrent loads (M2) |
| R4 | Every transaction ends up in one category from our list | `categorize/` | ✅ (M3; 0 rows fall to default) |
| R5 | User can correct a category; correction stays after reload | `category_overrides` table | ✅ (M5: inline dropdown, dot + reset, undo toast) |
| R6 | Income & expenses per month chart | `MonthlyChart` | ✅ (M4; click a bar opens the month) |
| R7 | Expenses by category | `CategoryBars` | ✅ (M4; top 8 + show all) |
| R8 | Filters for period and account | header selects, `state/filters.ts`, `filters.py` | ✅ (M4; filters live in the URL) |
| R9 | Transaction list with search | `TxnTable` | ✅ (M5; search, filters, server-side sort, pages) |
| R10 | Click month / category → its transactions | URL filters | ✅ (M4 navigation + M5 list; totals match the dashboard, tested) |
| R11 | README with the one command + link to screen recording (≤ 5 min) | `README.md` | 🟨 README done (M6); recording link to add — **candidate** |
| R12 | DESIGN.md ≤ 2 pages (diagram, data findings, 5 decisions, weaknesses) — **written by the candidate** | `DESIGN.md` | ⬜ |
| R13 | AI-NOTES.md (tools, own decisions, prompts as written, one AI mistake) — **written by the candidate** | `AI-NOTES.md` | ⬜ |
| R14 | Public GitHub repo with real, incremental commit history | GitHub | ⬜ **candidate** commits and pushes |
| R15 | Data files used unchanged | `data/` copied byte-for-byte, `.gitattributes` keeps CRLF | ✅ |

---

## 2. Decisions (agreed)

| # | Decision | Rejected | Why |
|---|---|---|---|
| D1 | Backend: Python 3.12 + FastAPI | Node | Candidate's strength; Pydantic validation; auto OpenAPI docs |
| D2 | Storage: SQLite via stdlib `sqlite3`, hand-written SQL | ORM, Postgres | Zero setup, one file, aggregations are plain `GROUP BY`; easy to explain |
| D3 | Parsing: stdlib `csv` / `json` | pandas | Row-level control over dirty lines; fewer dependencies |
| D4 | Money stored as signed integer paise | floats | No rounding drift; card file is already in minor units |
| D5 | Stable ids: `bank:<Ref No>`, `card:<id>`; upsert on reload | delete-and-reinsert, row hashes | Ref No / id are unique except true duplicates → dedupe for free; overrides keyed to them survive |
| D6 | User corrections in a separate `category_overrides` table | overwriting the category column | A reload can never touch them |
| D7 | Transfers (card bill payments, own-account transfers) and SIP investments excluded from income/expense totals | counting them | Card bill payment would double-count ~₹4L of card purchases |
| D8 | Refunds and money back from friends reduce spending in their category, in the month they post | treat as income | Income should mean earned money |
| D9 | Failed payments + their reversals both excluded | keep both (net zero) | They never happened; would inflate counts and category totals |
| D10 | Months bucketed in IST (`+05:30`) | UTC | Both files are Indian; UTC would move late-night transactions |
| D11 | Offset pagination (`page`, `page_size`, `total`) + whitelisted sort + one shared filter builder | cursor/keyset pagination | ~800 rows; sketch shows "1 to 50 of 97"; keyset noted as scale-up path |
| D12 | Frontend: React + TypeScript + Vite + Recharts; filters live in the URL | plain JS; global store | Typed API shapes; URL makes click-through & back button work |
| D13 | Docker: one container (frontend built, served by FastAPI) on :8000 | two containers | Simpler one-command start |
| D14 | `npm start` alternative: root `package.json` creates venv, runs backend + Vite dev server | Makefile | Asked for by candidate |
| D15 | Files load automatically at startup + Reload button (`POST /api/imports`) | manual only | Matches sketch |
| D16 | Money displayed in Indian grouping, ₹1,12,672.00 | western 1,112,672 | INR data; the sketch numbers are placeholders |
| D17 | Commits: assistant stops at each milestone and proposes a message; candidate commits | assistant commits | Candidate owns the history |
| D18 | Caching keyed by a `data_version` counter in SQLite: in-process LRU of query results + HTTP ETag / 304 (`Cache-Control: no-cache`) | TTL cache; Redis; manual invalidation | Version only moves on a real change (insert/update, later user corrections), so stale numbers are impossible and an unchanged reload keeps caches warm; works across worker processes; no extra service |
| D20 | Per-row **quality** status: `ok` / `fixed` (repaired by a documented rule, e.g. date fallback, `--` from balance) / `needs_review` (e.g. no rule and no card label), with the reasons kept in `notes` | rejecting such rows; no status | Questionable rows are kept, flagged, filterable, and shown with a warning icon in the list |
| D21 | Keep source values next to normalised ones: `value_date`, `posted_at` (full timestamp with offset), `source_type`, `original_label`, original Txn Date text in `raw` | only the raw JSON | Traceability, and the UI can show them without parsing JSON |
| D22 | Each import run stores the SHA-256 of each file, and the load uses `BEGIN IMMEDIATE` + `busy_timeout` | in-process lock only | Answers "which file version made this row"; two loads from two processes cannot interleave |
| D23 | Category changes keep a history table (old → new, when) besides the current override | override only | Powers "changed by you · was Eating out" and reset |
| D24 | Reconciliation tests: category totals = expense total; a small hand-calculated sample matches the API | only per-parser tests | Proves the numbers, not just the parsing |
| R-1 | *Rejected from the reference notes:* file upload endpoints (multipart) | — | Brief says the backend loads the two given files; Reload covers re-import |
| R-2 | *Rejected:* payments without a category | — | Brief requires every transaction in one category → `Transfer` |
| R-3 | *Rejected:* separate `refund` type | — | Refunds stay `expense` with a positive amount so sums stay simple; the UI derives a "Refund" tag |
| D25 | Schema changes as numbered SQL migrations (`app/migrations/NNN_*.sql`, `PRAGMA user_version`), each in its own transaction | rebuild DB on change; ORM migration tool | Keeps `import_runs` history and (from M3) user corrections across upgrades; no extra dependency |
| D26 | One `GET /api/dashboard` (period, totals incl. gross/refunds, previous period, monthly, account split, categories, top merchants, not-counted) — replaces the separate totals/categories endpoints planned for M4; `/api/summary/monthly` stays | several endpoints only | Candidate's mock loads the screen in one call; one cache entry per filter set |
| D27 | The **category decides how a row counts**: category group → kind (income / expense / transfer / investment / excluded), read through view `v_transactions`; the automatic category always agrees with the importer's kind (tested); income categories refused on money going out | category as a label only, kind fixed by importer | A correction to "Transfer" or "Investments" should leave the totals — that is what correcting means; still impossible to file a debit as Salary |
| D28 | Categorisation rules in code (`categorize/rules.py`), order: importer kind → line type → merchant → description → card label → Other (needs_review); the reason is stored in `category_source` | rules table in the DB (planned) | No rules editor in the app, so a table adds nothing; code rules are reviewed and tested; reason per row explains every category |
| D29 | Cache keys and ETags include a random per-database id (`app_state.db_id`) next to the data version | version only | A recreated database restarts at version 1 and must never match old cache entries (found by the M3 tests) |
| D19 | UI target = candidate's mock (emergent preview), rebuilt in our frontend with real data; mock-only parts dropped (see §8) | ship the bare M1 page | Candidate-supplied design |

### Assumptions (brief is silent — to be copied into DESIGN.md by the candidate)
- A1 Credit-card purchase counts as an expense on its posted date, not when the bill is paid.
- A2 ATM cash and wallet top-ups (PayZip) are expenses (we cannot see what they bought).
- A3 Insurance premium and the card annual fee are expenses.
- A4 Interest credit is income.
- A5 Bank row with invalid `Txn Date` (31/02/2026) uses `Value Date`.
- A6 Bank row with `--` debit: amount derived from the change in running balance (₹95.00).

---

## 3. Data findings (drives the importer)

**Bank CSV** — 486 data rows + header + TOTAL footer
- DD/MM/YYYY dates; quoted amounts with thousands separators.
- `31/02/2026` invalid Txn Date (value date 01/03/2026), and that row is out of order.
- Exact duplicate rows: Ref 520104369 (P FRIEND 2,500, 11/05) and 520108831 (TEA POINT 60, 11/10) — balance doesn't move on the copy.
- `--` in Debit on 03/07/2026 (Tea Point) → 95.00 from balance.
- `TOTAL` footer row.
- 3 `REV-UPI/... PAYMENT FAILED` reversals (Fuel Station 09/02, QuickCab 21/06, Fresh Mart 03/09).
- ~10 description formats: `UPI-NAME-vpa-ref`, `UPI/DR/ref/NAME/bank/note`, `UPI/CR/...`, `POS 4591XX NAME`, `NEFT CR-...`, `IMPS-...-RENT`, `ACH D- ...`, `ATM WDL`, `BILLPAY DR-MTB CREDIT CARD`, `TRF TO/FROM OWN A/C`, `SMS ALERT CHARGES`, `INTEREST CREDIT`.
- Merchant spelling variants: TEA POINT / TEAPOINT / Tea Point; DAILY BASKET / DAILYBASKET; FRESH MART / FRESHMART STORE 12; QUICKCAB / QUICKCAB RIDES / QuickCab; PHARMACY PLUS / PHARMACYPLUS 044; BREW ROOM CAFE / BREWROOM.
- People: K COLLEAGUE, P FRIEND, M COUSIN — money both ways (bill splits).
- Salary 85,000 → 92,000 from April 2026; annual bonus 40,000 on 20/10/2026.
- Running Balance column available for validation.
- **Verified in M1:** after dropping the 2 duplicates and deriving the `--` amount (95.00), our debit total equals the TOTAL footer exactly (1,263,996.60), credits match (1,155,506.00), the closing balance matches (31,724.80), and every kept line follows from the previous running balance. The footer itself excludes the duplicates.
- The original bank file uses **CRLF** line endings. The copy first placed in the project had been converted to LF (by an editor); the original was restored byte-for-byte and `.gitattributes` (`data/* -text`) stops git converting it.

**Credit card JSON** — 321 entries, newest first
- `amount_minor` in paise; positive = charge, negative = refund/payment.
- ISO timestamps with `+05:30`.
- Duplicate id `ctx_eefdeaa0` (Cineplex 494.00, 01/08).
- `type`: charge, refund, payment, fee. 12 monthly `PAYMENT RECEIVED` = bank `BILLPAY` rows (same amounts).
- `label` null on **39** entries and inconsistent (CLOUDBOX sometimes OTHER, sometimes null). Types: 302 charge, 12 payment, 6 refund, 1 fee. Signs always agree with type; no entry misses a required field (still validated).
- `HOMEKART ONLINE *NNNNN` — order suffix varies.
- Refunds that match a charge (Style Street 3,714 / 2,342; HomeKart *33325, *21904, *81584) and one partial (Skyways 2,300).

**Verified in M2:** all 12 card bill payments match a bank `BILLPAY` (same amount, ≤ 3 days); both sides total 4,30,014.65. Card charges 4,46,870.40, fee 1,180.00, refunds 17,952.00.
**Year totals (M2, before categories):** income 11,17,979.00 · expenses 10,85,553.35 (gross 11,12,245.35 − money back 26,692.00) · net +32,425.65 · invested 1,20,000.00.

**M3 categories (12 months, expenses ₹10,85,553.35):** Rent 3,00,000 · Groceries 1,42,340.10 · Shopping 1,30,758 · Eating out 89,746 · Travel 84,626 · Bills & Utilities 74,295 · Cash withdrawal 53,000 · Transport 42,984 · Friends & family 31,800 (net of money back) · Fuel 28,800 · Subscriptions 28,776 · Health 20,507.45 · Wallet top-up 20,500 · Insurance 18,500 · Education 13,499 · Entertainment 4,171 · Fees & charges 1,250.80. Merchant rules cover every row; the card label is never needed. Our rule disagrees with the card label on 35 entries, on purpose: Streamflix/Tunebox ENTERTAINMENT → Subscriptions, Cloudbox OTHER → Subscriptions, Petal Florist OTHER → Shopping.

**After dedupe:** 804 transactions (bank 486 − 2 duplicates = 484, card 321 − 1 duplicate = 320). Tests will confirm these counts in M2.

---

## 4. Milestones

### M1 — Thin line: bank CSV → SQLite → API → monthly chart  ✅ (2026-12-28, not yet committed)
Scope
- [x] Repo skeleton (`backend/`, `frontend/`, `data/`), `.gitignore`, `.dockerignore`
- [x] Copy the two data files unchanged into `data/`
- [x] `schema.sql`: `transactions`, `import_runs` (others added in M3)
- [x] `importers/bank_csv.py`: amounts, dates, invalid-date fallback, `--` from balance, skip TOTAL, dedupe by Ref No
- [x] Minimal kind detection: income (credits) / expense (debits) / transfer (BILLPAY, TRF) / investment (SIP) / excluded (failed + reversal)
- [x] `pipeline.py`: upsert by id, record `import_runs`
- [x] Load on startup; `POST /api/imports`
- [x] `GET /api/summary/monthly`, `GET /api/meta`
- [x] Frontend: Vite + React + TS, one page with the monthly income/expense bar chart
- [x] `Dockerfile` + `docker-compose.yml` → http://localhost:8000
- [x] root `package.json` → `npm start`
- [x] Tests: bank parser edge cases, load-twice-same-totals
Done when: `docker compose up` and `npm start` both show the monthly chart from bank data; tests pass.

### Caching (added on request, after M1)  ✅ (2026-12-28, not yet committed)
- [x] `app_state.data_version`, bumped inside the import transaction only when rows are inserted/updated
- [x] `app/cache.py`: `VersionedCache` (thread-safe LRU, 512 entries) + `cached_response()` (ETag, 304, `X-Cache: HIT|MISS`)
- [x] `/api/summary/monthly` served through the cache; every new GET summary/list endpoint (M4, M5) uses `cached_response()` too
- [x] `/api/meta` reports `data_version` and cache hits/misses/entries
- [x] M3 hook: saving/clearing a category correction must call `bump_version()` in the same transaction
- [x] 7 tests in `test_cache.py` (HIT/MISS, per-filter keys, 304, unchanged reload keeps cache, changed file bumps version, LRU eviction)

### M2 — Credit card + data cleaning  ✅ (2026-12-28, not yet committed)
- [x] Schema additions (D20–D22): `source_type`, `value_date`, `posted_at`, `original_label`, `quality`; `import_runs.file_hashes`; small `accounts` table (bank, card ••7788) for labels
- [x] `importers/card_json.py` (paise, IST, types, duplicate id, required-field validation → skip + warning)
- [x] Card bill payment ↔ bank BILLPAY marked as transfer on both sides
- [x] Refund handling; failed-payment pairing
- [x] `merchants.py` normalisation
- [x] Tests for card parser + cross-file transfer matching

- [x] Numbered migrations (D25); M1 databases upgrade in place (tested, and on the Docker volume)
- [x] `GET /api/dashboard` (D26), cached; `categories` is empty until M3
- [x] Tests: card parser, merchants, hand-calculated dashboard sample, reconciliation on real files, migrations, concurrent loads (92 total)

### M3 — Categories & corrections  ✅ (2026-12-28, not yet committed)
- [x] Category list + kinds (`categories.py`)
- [x] ~~Rules table~~ rules in code (D28) + seed rules; card label fallback; default "Other"
- [x] `category_overrides` + `category_changes` history (D23); `PATCH` / `DELETE` endpoints; bump `data_version`
- [x] Card label mapping as fallback: FOOD_AND_DRINK→Eating out, GROCERY→Groceries, SHOPPING→Shopping, TRANSPORT→Transport, TRAVEL→Travel, HEALTH→Health, FUEL→Fuel, EDUCATION→Education, ENTERTAINMENT→Entertainment, OTHER→Other; no rule + no label → Other, `needs_review`
- [x] Test: override survives reload; every transaction has a category; category totals = expense total; hand-calculated sample (D24)

- [x] Migrations 003 (categories, overrides, history, `v_transactions`) and 004 (db id); categories synced from code at startup
- [x] `GET /api/categories`, `GET /api/transactions/{id}` (source values, notes, history)
- [x] 30 new tests (122 total); Docker: correction survives reload and container restart

### M4 — Dashboard  ✅ (2026-12-29, not yet committed)
- [x] ~~`GET /api/summary/totals`, `/api/summary/categories`~~ → folded into `GET /api/dashboard` (D26, done in M2)
- [x] Filters in the URL (`account`, `from`, `to`); `category`/`kind`/`q` move to M5 with the list endpoint
- [x] Header: tabs, account select, period select (presets, single months, custom range), last load, Reload button
- [x] KPI cards (~~real sparklines~~ removed later at candidate's request; "vs previous" only when the previous period is complete), monthly chart, category bars, account split, top merchants, "Money not counted"
- [x] Click month / category → `/transactions?…` with filters in URL (placeholder page until M5)
- [x] Loading skeleton, error and empty states
- [x] `npm run build` clean; checked with screenshots via `npm start` and Docker (1440 px and 1024 px)

### M5 — Transactions page  ✅ (2026-12-29, not yet committed)
- [x] `GET /api/transactions` (cached): shared filters + `category`, `kind`, `direction`, `quality` (incl. `issues`), `changed`, `q`; whitelisted `sort` with id tie-breaker; `page` / `page_size` ≤ 200; returns `total`, `pages`, `money_in`, `money_out` over all matching rows
- [x] Search: description, merchant, category (LIKE with wildcards escaped) or exact reference
- [x] Table: sort headers (In = largest in first, Out = largest out first), pager with rows-per-page, inline category select (income categories disabled on a debit), blue dot + reset, undo toast
- [x] Tags "Refund" / "Money back" / "Not counted"; quality icon with the import notes; quality filter
- [x] Expandable row: source values, import notes, category history
- [x] Toolbar: search (debounced, in URL), category, type, data quality, "Changed by you", clear filters; any filter change returns to page 1
- [x] 34 tests (156 total), incl. "every category's rows add up to the dashboard figure"; clicks checked by driving headless Chrome; Docker checked

### M6 — Polish & docs  ✅ build side (2026-12-29, not yet committed) · ⬜ candidate side
- [x] ~~Reload button + "last load"~~ (done in M4)
- [x] Load details panel ("Last load" in the header): per file rows read / kept / duplicates / skipped / fixed / needs review, SHA-256, cross-checks (bank TOTAL row debits, credits, closing balance; card bill payments matched; currency), what the import changed (line by line), link to the repaired rows, earlier loads, reload button; Esc closes, focus moves to Close
- [x] `GET /api/imports` returns `checks` per file; `limit` validated (1–100); run times in milliseconds
- [x] ~~Loading / empty / error states~~ (done in M4) + error boundary for rendering bugs
- [x] ~~Apply UI mock screens~~ (dashboard done in M4; transactions page in M5)
- [x] Page titles per screen, favicon, meta description
- [x] README for reviewers: one command, npm alternative, features, counting rules, tests, reset, API table, layout
- [x] Clean-copy check (only files git would commit): Docker, `npm start` (fresh venv + npm ci), `npm test` all pass; 4 new tests (160 total)
- [ ] **Candidate:** write DESIGN.md and AI-NOTES.md (README already links them)
- [ ] **Candidate:** record the ≤ 5 min video, put the link in README
- [ ] **Candidate:** commit and push

---

## 5. Deviation log

Any time the build differs from this plan, add a row. Nothing is changed silently.

| Date | Milestone | Planned | Actual | Reason | Impact |
|---|---|---|---|---|---|
| 2026-12-28 | M1 | Copy data files unchanged | Project copy of bank CSV had LF line endings; restored original (CRLF) from the candidate pack, added `.gitattributes` | Brief: use files unchanged | None on numbers; protects R15 |
| 2026-12-28 | M1 | Filters builder in M4 | `queries/filters.py` created in M1 with `account`, `from`, `to`, `month` | Monthly endpoint needed period/account anyway | M4 adds category/kind/q to the same file |
| 2026-12-28 | M1 | README in M6 | Minimal README written in M1 | One-command start must be documented from the first commit | M6 finishes it (recording link) |
| 2026-12-28 | M1 | Recharts default animation | Bar animation turned off | Bars did not render in headless screenshot; also avoids re-animating on every filter change | Visual only |
| 2026-12-28 | M3 | Rules table + seed rules | Rules in code (D28) | No rules editor; code is tested and reviewed | Adding a merchant = one line in `rules.py` |
| 2026-12-28 | M3 | Category only labels a row | Category decides the kind (D27) | Corrections to Transfer/Investments must leave the totals | All read queries use `v_transactions` |
| 2026-12-28 | M3 | — | Database id added to cache keys (D29) | Weakness found while testing two databases | None for users |
| 2026-12-28 | M3 | — | FitZone Gym filed under Subscriptions (monthly membership), Petal Florist under Shopping | Judgment call; user can correct | — |
| 2026-12-28 | M2 | Schema via `CREATE TABLE IF NOT EXISTS` | Numbered migrations (D25) | New columns on a table that already holds data | Future schema changes = new migration file |
| 2026-12-28 | M2 | Dashboard endpoints in M4 | `GET /api/dashboard` built in M2 without categories (D26); separate totals/categories endpoints dropped | Candidate asked for it now | M3 fills `categories`; M4 is frontend only |
| 2026-12-28 | M2 | — | Merchant cleaning strips trailing numbers, so `FUEL STATION 21` shows as "Fuel Station" | Same rule joins `FRESHMART STORE 12`, `PHARMACYPLUS 044` | Cosmetic |
| 2026-12-28 | after M1 | — | Adopted D20–D24 from candidate's reference notes into M2–M6; rejected upload endpoints, uncategorised payments, separate refund type | Reference review | Schema grows in M2 |
| 2026-12-28 | after M1 | Caching not in plan | Two-layer cache keyed by data version (D18) | Requested by candidate | All read endpoints must go through `cached_response()`; writes must `bump_version()` |
| 2026-12-28 | after M1 | UI: build to `docs/UI-BRIEF.md`, style in M6 | Candidate's mock becomes the UI target; styling may start with M4 | Mock delivered | Frontend adds Tailwind + router + query library (M4) |
| 2026-12-28 | M1 | Kind for unmatched reversal not specified | A `REV-` line with no matching failed payment becomes a refund (expense, +) with a warning | Keeps totals balanced if the original is outside the file | None on current data (all 3 match) |
| 2026-12-29 | M6 | Load details panel, per-file checks in `/api/imports`, `limit` validation, error boundary, titles, favicon, full README, 4 tests (160 total) | `feat: load details panel, polish and README` |
| 2026-12-29 | M5 | `GET /api/transactions` (filters, search, sort, pages, sums), transactions page (toolbar, sortable table, inline category change with reset/undo, tags, quality icon, details row, pager), 34 tests (156 total) | `feat: transaction list with search, filters, sorting, paging and inline category edit` |
| 2026-12-29 | M4 | Reload button + last load in M6 | Built in M4 with toasts | It sits in the header from the mock | M6 only adds the load details panel |
| 2026-12-29 | M4 | Category/kind/q in the filter builder | Deferred to M5 | Only the list endpoint uses them | None |
| 2026-12-29 | M4 | — | `/api/meta` gains `account_details` (name, last4) | Account select and split show "Credit card ••7788" | Backend tests unchanged (122 pass) |
| 2026-12-29 | M4 | Mock's web fonts | System fonts, no font CDN | Works offline, no third-party request | Visual only |
| 2026-12-29 | M4 | Plain React | Added Tailwind v4, react-router, TanStack Query, lucide-react, sonner | Mock is Tailwind-based; URL filters; cached fetching | Charts code-split into their own chunk |
| 2026-12-29 | M5 | `kind` filter only | Added `direction` (in/out), `changed`, and `quality=issues` | Needed for "Refunds & money back", "Changed by you", and the quality filter | None |
| 2026-12-29 | M5 | — | List response also carries `money_in` / `money_out` for all matching rows | Header chips show the sums behind a click-through | One extra aggregate query (cached) |
| 2026-12-29 | M5 | — | Expandable details row (source values, notes, history) | Shows *why* a row was fixed or categorised; uses existing `GET /api/transactions/{id}` | — |
| 2026-12-29 | M5 | — | Search also matches category names and an exact reference number | Lets a reviewer jump to a row named in the data findings | — |
| 2026-12-29 | M6 | Panel works out checks from raw stats | Backend computes pass/fail checks (`run_checks`), tested | One place for the rules; the UI only displays | — |
| 2026-12-29 | M6 | — | Import run times stored to the millisecond (were seconds) | Panel shows how long a load took (~30 ms) | Older runs keep second precision |
| 2026-12-29 | M6 | — | Error boundary, page titles, favicon | Small polish found while testing | — |
| 2026-12-29 | M6 | Dot explained by tooltip only | Legend under the table: "A category you changed. The change stays after the next load." | Final check against the brief's sketch, which shows this line | — |
| 2026-12-29 | M6 | Period select with presets, single months and a custom from–to range | Custom range removed; presets (all data, last 3/6 months, each year) and single months remain; an older link with another range still shows it | Candidate's call: simpler header | API still accepts any `from`/`to` |
| 2026-12-29 | M6 | KPI cards with small monthly line charts | Line charts removed from the four cards; the monthly chart below shows the same trend | Candidate's call: cleaner cards | `Sparkline.tsx` deleted |

## 6. Change log

| Date | Milestone | What changed | Suggested commit |
|---|---|---|---|
| 2026-12-29 | M4 | Dashboard screen to the mock: header filters, KPI cards, monthly chart, category bars, account split, top merchants, not-counted note, click-through, Reload button, `account_details` in meta | `feat: dashboard screen with filters, KPIs, charts and click-through` |
| 2026-12-28 | Setup | `git init`, remote `origin` added; PLAN.md and docs/UI-BRIEF.md created | `docs: add build plan and UI brief` |
| 2026-12-28 | M3 | Category list, rules, label fallback, corrections + history, `v_transactions`, dashboard categories, `/api/categories`, `/api/transactions/{id}` (GET/PATCH, DELETE category), db id in cache keys, 30 tests (122 total) | `feat: categorise transactions and keep user corrections across reloads` |
| 2026-12-28 | M2 | Card importer, bill-payment matching, merchant cleaning, quality status, source columns, accounts table, file hashes, `BEGIN IMMEDIATE`, migrations 001/002, `GET /api/dashboard`, 47 new tests (92 total) | `feat: import credit card, match bill payments, add dashboard endpoint` |
| 2026-12-28 | after M1 | Backend caching: `app_state` table, `cache.py`, ETag/304 on `/api/summary/monthly`, cache stats in `/api/meta`, 7 tests (45 total) | `feat: cache read endpoints by data version (LRU + ETag)` |
| 2026-12-28 | M1 | Bank importer (dates, amounts, duplicates, `--` from balance, footer cross-check, failed-payment pairing), SQLite schema, idempotent upsert, import runs, `/api/meta`, `/api/imports`, `/api/summary/monthly`, monthly chart page, Dockerfile + compose, `npm start` / `npm test`, 38 tests | `feat: thin line from bank CSV to monthly chart` |

## 7. Open questions

| # | Question | Owner | Status |
|---|---|---|---|
| Q1 | UI mock screens from external design tool (based on `docs/UI-BRIEF.md`) | Candidate | ✅ received (emergent preview) |
| Q2 | Accept the mock-review changes in §8 (drop fake badges/sparklines/greeting, keep red expenses?) | Candidate | ✅ accepted |
| Q3 | Add a combined `GET /api/dashboard` (one request, one cache entry) as the mock expects, alongside the per-chart endpoints? | Candidate | ✅ done in M2 (D26) |

## 8. UI target — review of the candidate's mock

Source: emergent preview (Tailwind + shadcn/ui + lucide icons + TanStack Query + React Router + sonner toasts). Its own backend is paused, so it was rendered locally against stand-in data to review.

**Keep:** header (brand, Dashboard / Transactions tab with count, account + period selects, last load, Reload) · 4 KPI cards incl. *Invested* · Income & expenses bar chart with selected month outlined, click → month · "Where it goes" category bars, click → category · "Money not counted" note · Account split · Top merchants · Transactions: search, category + type selects, active-filter chips, count with In/Out totals, table (date, description + ref, merchant, account icon, category pill, In, Out), "Not counted" tag on muted rows, loading / empty / error states, reload toast.

**Change when building it with real data:**
1. KPI badges (`+4.2% vs prev period`, `Within your usual range`, `Healthy month`) and the sparklines are hard-coded → compute from data (change vs previous period, monthly series) or drop. Reviewers will check numbers.
2. "Good morning, Alex" — the person has no name in the data → neutral title ("Overview").
3. "Savings ••4219" — not in the data → "Bank account". Card ••7788 is real.
4. Chart tooltip appends " 2026" to every month → wrong for Dec 2025; use the API's month.
5. Period select has only fixed presets (all / last 3 / 2026 / May) → add custom from–to month.
6. Category list adds `Refund`, `Credit Card Payment`, `Self Transfer`, `Investment SIP`, `Failed Payment` → keep our list; add only **Failed payment** under *Not counted* so excluded rows also have a category (R4).
7. Table sorts only the loaded page in the browser → server-side sort (D11). Add the pager + page size (not visible in mock).
8. "In" column shows only `type === income` → refunds and money back (positive expense rows) must show in **In** too.
9. "Changed by you" dot + reset not visible in mock → add (R5).
10. "Preview state" switcher is mock-only → drop.
11. Expenses in red (mock) vs grey (brief) → candidate's call; keep mock unless told otherwise.
