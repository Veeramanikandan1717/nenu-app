# Design

## 1. The system

```mermaid
flowchart LR
  B[bank-account.csv] --> P[Importer<br/>parse · clean · match · categorise]
  C[credit-card.json] --> P
  P -->|upsert in one transaction| T[(transactions)]
  P --> R[(import_runs)]
  O[(category_overrides<br/>+ history)] --> V[[v_transactions<br/>correction wins]]
  T --> V
  V --> A[FastAPI<br/>one filter builder · cache]
  A --> UI[React<br/>Dashboard · Transactions]
  UI -->|PATCH category| O
```

- **Importer:** runs on start and on Reload. It parses and cleans both files into one shape (signed amount in paise, date), pairs failed payments, matches card bill payments, and gives each row a category. It writes everything in one transaction and records the run with its counts, warnings and checks.
- **SQLite:** `transactions` holds what came from the files. `category_overrides` holds the user's corrections, with their history. The view `v_transactions` puts the correction on top, so every query sees it.
- **API (FastAPI):** the dashboard and the transaction list use the same filter code. Read endpoints are cached and send ETags.
- **Frontend (React):** a dashboard and a transactions list. Filters live in the URL, so clicking a month or a category is just a link.
- **Run:** one Docker container serves the API and the built frontend. `npm start` does the same without Docker.

## 2. What I found in the data that changed the build

- **The bank file has broken lines:** a date of 31 February, an amount of `--`, two duplicate rows, and a TOTAL row at the end. The importer uses the value date for the bad date, works out the `--` amount from the running balance (₹95), and drops the duplicates by Ref No. I use the TOTAL row as a check: after cleaning, debits, credits and the closing balance match it to the paisa.
- **Card bill payments are in both files.** Counting them would count every card purchase twice (₹4,30,014.65). I match the 12 pairs (same amount, at most 3 days apart) and count both sides as transfers.
- **Some money is neither income nor spending:** transfers to my own other account, the monthly SIP (₹1,20,000), and three failed payments that were reversed. So I needed more types than income and expense.
- **The two files have different shapes.** The bank uses rupees with debit and credit columns. The card uses paise, takes its direction from `type`, and has timestamps, newest first. I turned both into one model and put card dates into months in Indian time.
- **Names are messy.** The same shop is spelled several ways, and 39 card entries have no label. I clean merchant names, my rules decide first, and the card label is only a fallback.

## 3. The five decisions that mattered most

**1. Stable ids and update-in-place.** Each row's id comes from the file (`bank:<Ref No>`, `card:<id>`) and every load updates by that id. I rejected deleting and reloading: corrections and their history point at those rows, and a wipe would make every load look like a change and throw away the cache. With update-in-place, a second load inserts 0 and updates 0 rows, and a test checks it.

**2. Corrections in their own table, through a view.** The import never touches `category_overrides`. I rejected a category column the import would overwrite. The category also decides how a row counts, so moving a payment to Transfer takes it out of the totals. Corrections survive reloads and restarts, keep a history, and can be reset.

**3. Money that isn't counted is kept and shown.** Bill payments, own transfers, the SIP and failed payments are stored with their own type and listed under "Money not counted". I rejected counting them (double counting) and deleting them (then the balance no longer adds up and nothing can be checked).

**4. SQLite, plain SQL, money in paise.** I rejected Postgres because it needs a server, which makes "one command" heavier. I rejected an ORM or pandas because they hide the SQL, and floats because they round. Sums are exact, which is why they can match the TOTAL row.

**5. Server-side filtering with one filter builder, and a cache keyed by data version.** I rejected sending all rows to the browser: the dashboard and list could drift apart, and it doesn't scale. I rejected a time-based cache because it can show old numbers. The version only moves when data really changes, so the cache is never stale. A test checks that the list adds up to the dashboard for every category.

## 4. What's weak, and what I'd change first for many users

**Weak today:**
- One user, no login. The file paths are fixed.
- A correction fixes one row; it doesn't teach the rules.
- Bill matching is a rule of thumb. A bill paid in two parts would be flagged, not matched.
- Search uses `LIKE` and paging uses offsets: fine for 800 rows, slow for millions.
- No frontend tests in the repo. I checked the UI with screenshots and scripted clicks.

**First changes for many users:**
1. User accounts with login; every row and correction belongs to a user.
2. File upload, with imports running in the background.
3. Postgres instead of SQLite.
4. Rate limiting on the API.
5. Full-text search, cursor paging, and a shared cache such as Redis.

## Assumptions

- Card timestamps go into months by their date in Indian time.
- A refund counts in the month it posts and reduces spending in its category.
- Money back from friends reduces "Friends & family" spending; it is not income.
- The SIP is an investment, shown separately, not an expense.
- Card bill payments and own-account transfers are transfers.
- A failed payment and its reversal are both left out.
- Rows with the same Ref No or card id are export duplicates.
- Interest is income. Bank charges and the card fee are "Fees & charges".
- One person, one currency (INR).
