# UI Brief: Money Dashboard

Please design desktop mock screens for a personal finance dashboard web app. All the data below is made up. This brief lists what must be on screen and which data each part shows. Layout, colours and visual style are your call: aim for clean, calm and data-focused, like a modern fintech admin.

---

## 1. Product in one paragraph

One person has two accounts: a **bank savings account** and a **credit card**. The app imports one year of their transactions (December 2025 to November 2026, about 800 in all). It sorts each one into a category and shows where the money comes from and where it goes. The user can filter by account and period, click into any month or category to see its transactions, search, and fix a transaction's category. A fixed category is marked, and the fix is kept.

## 2. Screens needed

1. **Dashboard** (main screen)
2. **Transactions** (list screen; the user lands here by clicking a month or category on the dashboard)
3. States for both screens: **loading**, **empty** ("no transactions match these filters"), **error** ("could not reach the server" with a retry button)
4. Optional: **Load details**, a small panel or modal shown after "Reload" with import stats

Target: desktop, 1440 px wide. It should also hold up at 1024 px. Mobile is nice to have.

---

## 3. Global header (both screens)

| Element | Content / behaviour |
|---|---|
| App title | "Money dashboard" |
| Navigation | Dashboard · Transactions |
| Account filter | Dropdown: **All accounts** / **Bank account** / **Credit card ••7788** |
| Period filter | Dropdown or range picker by month. Default **Dec 2025 – Nov 2026**. Presets: Last 12 months, Last 3 months, This year (2026), a single month, custom from/to month. |
| Last load | "Last load: today 10:42" |
| Reload button | Primary button "Reload". Re-imports both files. Shows a spinner while running, then a toast like "Reloaded: 804 transactions, 0 changed". |

The filters apply to everything on the screen and stay the same when moving between Dashboard and Transactions.

---

## 4. Dashboard screen

### 4.1 KPI cards (3 cards in a row)

| Card | Value example | Sub-text |
|---|---|---|
| Income | ₹11,26,719 | "12 months" (or the selected period) |
| Expenses | ₹10,96,485 | "12 months" |
| Net | +₹30,234 | green when positive, red when negative |

Optional small extras per card: change vs the previous period (▲ 4.2%), or a tiny sparkline.

Optional 4th card: **Invested**, ₹1,20,000 ("SIP, not counted as expense").

### 4.2 Income and expenses by month (main chart)

- Grouped bar chart: 12 months on the x axis (D J F M A M J J A S O N, or "Dec 25 … Nov 26"), two bars per month: **Income** and **Expenses**.
- Hover tooltip: month name, income, expenses, net.
- **Click a month** → goes to Transactions filtered to that month. Show the hovered or selected month highlighted (the reference sketch uses a dashed outline around May).
- Legend: Income, Expenses.

Approximate values to use in the mock (₹):

| Month | Income | Expenses |
|---|---|---|
| Dec 2025 | 85,438 | 74,492 |
| Jan 2026 | 86,050 | 1,22,715 |
| Feb 2026 | 85,000 | 77,277 |
| Mar 2026 | 86,504 | 79,222 |
| Apr 2026 | 94,040 | 78,813 |
| May 2026 | 92,100 | 1,16,192 |
| Jun 2026 | 92,817 | 96,447 |
| Jul 2026 | 93,400 | 81,077 |
| Aug 2026 | 92,000 | 1,05,003 |
| Sep 2026 | 93,170 | 87,024 |
| Oct 2026 | 1,32,550 (includes ₹40,000 bonus) | 1,05,621 |
| Nov 2026 | 93,650 | 72,603 |

### 4.3 Expenses by category

- Horizontal bar list, sorted largest first: category name, bar, amount. Optional: % of total and transaction count.
- **Click a category** → goes to Transactions filtered to that category (and the current period/account).
- Show the top 8–10 categories and roll the rest into "Other", or show all of them with scrolling.

Approximate values for the mock (₹, 12 months):

| Category | Amount |
|---|---|
| Rent | 3,00,000 |
| Shopping | 1,11,000 |
| Groceries | 98,000 |
| Travel | 84,600 |
| Eating out | 82,000 |
| Bills & Utilities | 72,000 |
| Health | 30,000 |
| Transport | 28,000 |
| Insurance | 18,500 |
| Fuel | 16,000 |
| Subscriptions | 12,000 |
| Education | 13,500 |
| Other | 40,000 |

### 4.4 Optional dashboard extras (nice to have, design if space allows)
- **Top merchants** list (Fresh Mart, Spice Garden Restaurant, HomeKart Online, QuickCab…).
- **Money not counted** note: "Card bill payments ₹4,29,013 and own-account transfers are excluded so card spending isn't counted twice." Small info text or tooltip.
- **Bank vs card split** of expenses (small donut or stacked bar).

---

## 5. Transactions screen

### 5.1 Filter row
- Month / period (same as the header, or a local override chip such as "May 2026 ✕")
- Account: All / Bank / Card
- Category: All / pick one (multi-select is a plus)
- Type: All / Income / Expense / Transfer / Investment
- Search box: "Search description or merchant"
- Active filters shown as removable chips, plus a "Clear all" link
- Result count: "97 transactions · In ₹92,000 · Out ₹1,16,192"

### 5.2 Table columns

| Column | Example | Notes |
|---|---|---|
| Date | 09 May 2026 | sortable |
| Description | `UPI/DR/3396…/FRESH MART/okbank` | raw bank or card text, truncated with full text on hover |
| Merchant | Fresh Mart | cleaned name, small or secondary text under the description is fine |
| Account | Bank / Card | small tag or icon |
| Category | dropdown pill "Groceries ▾" | editable in place |
| In | 92,000.00 | green, credits only |
| Out | 1,840.50 | debits only |

- Sortable headers: Date, Description, Account, Category, Amount (arrow shows direction). Default: newest first.
- **User-changed marker**: a dot next to the category pill, with a legend at the bottom: "● A category you changed. The change stays after the next reload." Hovering the dot shows "Changed by you · was: Eating out". There's a small "Reset" action to go back to the automatic category.
- **Muted rows**: transfers, investments and failed payments are shown greyed or with a tag ("Transfer, not counted", "Failed payment, reversed") so the user understands why they're not in the totals.
- Pagination footer: "1–50 of 97" with ‹ › and a page-size select (25 / 50 / 100).
- Row click (optional): side drawer with full details: raw text, reference number, value date, running balance (bank), original card label (card), category history.

### 5.3 Category dropdown (inline edit)
- Opens a list of all categories, grouped:
  - **Income:** Salary, Interest, Other income
  - **Spending:** Rent, Groceries, Eating out, Transport, Fuel, Shopping, Travel, Bills & Utilities, Subscriptions, Health, Entertainment, Education, Insurance, Cash withdrawal, Wallet top-up, Friends & family, Fees & charges, Other
  - **Not counted:** Transfer, Investments
- Optional checkbox: "Apply to all *Tea Point* transactions".
- After saving: a brief success toast, and the dot marker appears.

### 5.4 Sample rows for the mock

| Date | Description | Merchant | Account | Category | In | Out |
|---|---|---|---|---|---|---|
| 01 May 2026 | NEFT CR-EXAMPLE SOFTWARE PVT LTD-SALARY MAY 2026 | Example Software | Bank | Salary | 92,000.00 | |
| 03 May 2026 | IMPS-178973691368-R LANDLORD-RENT MAY 2026 | R Landlord | Bank | Rent | | 25,000.00 |
| 05 May 2026 | ACH D- INDEXGROW MUTUAL FUND-SIP-00998877 | IndexGrow MF | Bank | Investments *(muted)* | | 10,000.00 |
| 08 May 2026 | SKYWAYS AIR | Skyways Air | Card | Travel | | 10,055.00 |
| 09 May 2026 | FRESH MART | Fresh Mart | Card | Groceries | | 2,105.50 |
| 10 May 2026 | UPI-AQUA WATER AND MAINTENANCE-aquawaterand@okbank-… | Aqua Water | Bank | Bills & Utilities | | 2,400.00 |
| 14 May 2026 | POS 459100XXXXXX1234 TEAPOINT | Tea Point | Bank | Eating out ● | | 60.00 |
| 15 May 2026 | BILLPAY DR-MTB CREDIT CARD XX7788 | Card bill payment | Bank | Transfer *(muted)* | | 22,299.00 |
| 18 May 2026 | STAYINN HOTELS | StayInn Hotels | Card | Travel | | 11,107.00 |
| 24 May 2026 | SKYWAYS AIR (refund) | Skyways Air | Card | Travel | 2,300.00 | |
| 04 May 2026 | STREAMFLIX | Streamflix | Card | Subscriptions | | 649.00 |

---

## 6. Data available per transaction (for designers and tooltips)

| Field | Bank | Card | Notes |
|---|---|---|---|
| Date | ✔ (DD/MM/YYYY) | ✔ (date + time) | |
| Value date | ✔ | – | |
| Description (raw) | ✔ | merchant name | |
| Merchant (cleaned) | ✔ derived | ✔ | |
| Reference no. / id | ✔ | ✔ | |
| Amount | ✔ | ✔ | |
| Running balance | ✔ | – | could show a small balance line chart for the bank account |
| Card company's label | – | ✔ (sometimes empty) | e.g. FOOD_AND_DRINK |
| Card entry type | – | charge / refund / payment / fee | |
| Category | ✔ | ✔ | auto or changed by the user |
| Type | income / expense / transfer / investment / excluded | | |

## 7. Formatting rules
- Currency: Indian Rupee with Indian digit grouping: **₹1,12,672.00** in tables, **₹11.3L** or **₹11,26,719** in KPI cards.
- Dates: "09 May 2026" in tables, "May 2026" for months, "Dec 25" on chart axes.
- Amounts are right-aligned with tabular (monospaced) numerals.
- Income/positive in green and expenses in neutral or grey, not red (spending isn't an error). Use red only for a negative net.
- Accessible: colour is never the only signal (In/Out columns, + / − signs), WCAG AA contrast.

## 8. Interactions summary
- Dashboard → click a month bar → Transactions filtered to that month.
- Dashboard → click a category → Transactions filtered to that category.
- Filters are kept in the URL: shareable, and the back button returns to the dashboard.
- Reload → spinner → toast with stats → numbers stay the same, and changed categories are kept.

## 9. Deliverables requested from the design tool
1. Dashboard: default state, and with a month hovered/selected
2. Transactions: May 2026 filtered, with one category dropdown open and one row showing the "changed" dot
3. Loading, empty and error states (can be small frames)
4. Reload toast / load details panel
5. A short style guide: colours, type scale, spacing, components (button, dropdown, chip, pill, table row, card)
