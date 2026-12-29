"""The one category list. Every transaction ends up in exactly one of these.

Each category belongs to a group, and the group decides how the transaction
counts on the dashboard (its `kind`):
    income       -> income
    spending     -> expense (money out adds, money back such as refunds subtracts)
    not counted  -> transfer / investment / excluded (never income or expense)

So a user correction can also move a transaction in or out of the totals,
e.g. re-filing a payment as "Transfer".
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    name: str
    group: str  # 'income' | 'spending' | 'not_counted'
    kind: str  # income | expense | transfer | investment | excluded
    money_in_only: bool = False  # income categories make no sense on money going out


CATEGORIES: list[Category] = [
    Category("Salary", "income", "income", money_in_only=True),
    Category("Interest", "income", "income", money_in_only=True),
    Category("Other income", "income", "income", money_in_only=True),
    Category("Rent", "spending", "expense"),
    Category("Groceries", "spending", "expense"),
    Category("Eating out", "spending", "expense"),
    Category("Transport", "spending", "expense"),
    Category("Fuel", "spending", "expense"),
    Category("Shopping", "spending", "expense"),
    Category("Travel", "spending", "expense"),
    Category("Bills & Utilities", "spending", "expense"),
    Category("Subscriptions", "spending", "expense"),
    Category("Health", "spending", "expense"),
    Category("Entertainment", "spending", "expense"),
    Category("Education", "spending", "expense"),
    Category("Insurance", "spending", "expense"),
    Category("Cash withdrawal", "spending", "expense"),
    Category("Wallet top-up", "spending", "expense"),
    Category("Friends & family", "spending", "expense"),
    Category("Fees & charges", "spending", "expense"),
    Category("Other", "spending", "expense"),
    Category("Transfer", "not_counted", "transfer"),
    Category("Investments", "not_counted", "investment"),
    Category("Failed payment", "not_counted", "excluded"),
]

BY_NAME: dict[str, Category] = {c.name: c for c in CATEGORIES}
GROUP_LABELS = {"income": "Income", "spending": "Spending", "not_counted": "Not counted"}


def sync_categories(conn) -> None:
    """Make the `categories` table match this list (insert / update; never delete,
    so a correction that points at a category can never dangle)."""
    for order, c in enumerate(CATEGORIES):
        conn.execute(
            """INSERT INTO categories (name, grp, kind, money_in_only, sort_order) VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(name) DO UPDATE SET grp = excluded.grp, kind = excluded.kind,
                   money_in_only = excluded.money_in_only, sort_order = excluded.sort_order""",
            (c.name, c.group, c.kind, int(c.money_in_only), order),
        )
