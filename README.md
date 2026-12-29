# Money Dashboard

Reads one year of made-up transactions from a bank account (`data/bank-account.csv`) and a credit card (`data/credit-card.json`), cleans and stores them in SQLite, and shows where the money went: income and expenses by month, spending by category, and every transaction, with categories you can correct.

**Screen recording (≤ 5 min):** https://drive.google.com/file/d/1sxeNBjXjar0bTHhRRvfrNyfg4TzdyCOo/view?usp=sharing

## Start it

```bash
docker compose up --build
```

Open **http://localhost:8000**. The API docs are at http://localhost:8000/docs.

**Without Docker** (needs Python 3.10+ and Node 20.19+):

```bash
npm start
```

Open **http://localhost:5173**. The first run creates `backend/.venv` and installs the packages; later runs start in a few seconds.

The backend loads both files when it starts. The **Reload** button (or `POST /api/imports`) loads them again, and loading again changes no number.

## What you can do

- **Dashboard:** income, expenses, net savings and investments for any period and account; a monthly income and expense chart; spending by category; account split; top merchants; and a note on the money that is deliberately not counted (card bill payments, own-account transfers, the SIP, failed payments).
- **Click a month or a category** to open exactly the transactions behind that number.
- **Transactions:** search, filter (category, type, data quality, "changed by you"), sort any column, page through the results, and change a category in the row. Corrections are marked with a dot, can be reset, and survive reloads and restarts.
- **Load details:** click "Last load" in the header to see what each file import read, kept, dropped and fixed, and the cross-checks against the bank's own TOTAL row.

Filters live in the address bar, so any view can be bookmarked or shared, and the back button works.

## How the numbers are counted

Card bill payments and transfers between your own accounts move money but are not spending, so they are left out of income and expenses (counting both the card purchase and the bill would count it twice). The SIP is shown as invested, not spent. Refunds and money paid back by friends reduce spending in their category. Failed payments and their reversals are left out.

The reasoning, the data problems found in the files and how each one is handled are in [DESIGN.md](DESIGN.md).

## Tests

```bash
npm test
```

160 backend tests: the importers on every dirty line in the files, "loading twice changes nothing", category totals adding up to the expense total, the list endpoint agreeing with the dashboard, corrections surviving reloads, and the cache.

## Start again with a fresh database

This removes your category corrections.

```bash
docker compose down -v        # Docker: removes the database volume
rm -f var/money.db*           # npm start: removes the local database
```

## API

| Endpoint | What it returns |
|---|---|
| `GET /api/dashboard` | Totals, previous period, monthly series, categories, accounts, top merchants, money not counted |
| `GET /api/transactions` | Filtered, searched, sorted, paged list, with money in and out for all matching rows |
| `GET /api/transactions/{id}` | One transaction with its source values, import notes and category history |
| `PATCH /api/transactions/{id}` | Correct the category: `{"category": "Groceries"}` |
| `DELETE /api/transactions/{id}/category` | Go back to the automatic category |
| `GET /api/categories` | The category list, how each one counts, and how many rows use it |
| `GET /api/summary/monthly` | Income and expenses per month |
| `POST /api/imports`, `GET /api/imports` | Load the files again; recent loads with per-file counts and checks |
| `GET /api/meta`, `GET /api/health` | Accounts, data range, last load, cache stats; health check |

All list and summary endpoints take `account` (`bank` / `card`), `from` and `to` (`YYYY-MM`) or `month`. Money is in integer paise (₹1.00 = 100). Read endpoints send an `ETag` and answer `304 Not Modified` when nothing has changed.

## Layout

```
backend/app/importers/    bank CSV and card JSON parsers, merchant names, matching, storing
backend/app/categorize/   category list, rules, user corrections
backend/app/queries/      SQL for the dashboard and the transaction list
backend/app/api/          FastAPI routes
backend/app/migrations/   numbered SQL schema files
backend/tests/            pytest
frontend/src/             React + TypeScript (Vite, Tailwind, Recharts, TanStack Query)
data/                     the two data files, unchanged
scripts/start.mjs         used by npm start and npm test
```

Also in the repo: [DESIGN.md](DESIGN.md) (design and decisions), [AI-NOTES.md](AI-NOTES.md) (how AI tools were used), [PLAN.md](PLAN.md) (build plan, deviations and change log).
