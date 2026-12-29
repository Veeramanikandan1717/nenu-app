"""Pick the automatic category for a transaction.

Order (first answer wins), and the reason is stored in `category_source`:
  1. how the importer counted it: income / transfer / investment / failed payment
  2. what kind of line it is: card fee, bank charges, ATM cash
  3. the cleaned merchant name (MERCHANTS below)
  4. words in the description (rent paid by IMPS)
  5. the card company's own label (card only)
  6. "Other", flagged needs_review so the user can fix it

The automatic category always agrees with the importer's kind (a test checks
this on the real files), so before any user correction the totals are exactly
what the importer decided.

Rules live in code rather than a database table: they are reviewed and
tested with the rest of the code, and there is no rules editor in the app.
"""

from ..importers.records import Txn

MERCHANTS: dict[str, str] = {
    # Rent
    "R Landlord": "Rent",
    # Groceries
    "Daily Basket": "Groceries",
    "Fresh Mart": "Groceries",
    # Eating out
    "Tea Point": "Eating out",
    "Green Bowl": "Eating out",
    "Brew Room Cafe": "Eating out",
    "Spice Garden Restaurant": "Eating out",
    "Pizza Corner": "Eating out",
    # Transport / fuel
    "QuickCab": "Transport",
    "Metro Rail Recharge": "Transport",
    "Fuel Station": "Fuel",
    # Bills
    "Fibernet Broadband": "Bills & Utilities",
    "City Power Board": "Bills & Utilities",
    "Aqua Water & Maintenance": "Bills & Utilities",
    "TalkMobile Recharge": "Bills & Utilities",
    # Subscriptions
    "Streamflix": "Subscriptions",
    "Tunebox": "Subscriptions",
    "Cloudbox Storage": "Subscriptions",
    "FitZone Gym": "Subscriptions",
    # Health
    "Pharmacy Plus": "Health",
    "Care Clinic": "Health",
    # Shopping
    "HomeKart Online": "Shopping",
    "Style Street": "Shopping",
    "Gadget World": "Shopping",
    "Book House": "Shopping",
    "Petal Florist": "Shopping",
    # Travel / entertainment / education / insurance
    "Skyways Air": "Travel",
    "StayInn Hotels": "Travel",
    "Cineplex Movies": "Entertainment",
    "LearnHub Courses": "Education",
    "Secure Life Insurance": "Insurance",
    # Wallet, people
    "PayZip Wallet": "Wallet top-up",
    "K Colleague": "Friends & family",
    "P Friend": "Friends & family",
    "M Cousin": "Friends & family",
}

# Card company's labels -> our categories (fallback only).
CARD_LABELS: dict[str, str] = {
    "FOOD_AND_DRINK": "Eating out",
    "GROCERY": "Groceries",
    "SHOPPING": "Shopping",
    "TRANSPORT": "Transport",
    "TRAVEL": "Travel",
    "HEALTH": "Health",
    "FUEL": "Fuel",
    "EDUCATION": "Education",
    "ENTERTAINMENT": "Entertainment",
    "OTHER": "Other",
}

BY_KIND = {"transfer": "Transfer", "investment": "Investments", "excluded": "Failed payment"}
BY_SOURCE_KIND = {"fee": "Fees & charges", "CHARGES": "Fees & charges", "ATM": "Cash withdrawal"}


def auto_category(txn: Txn) -> tuple[str, str]:
    """Returns (category, why)."""
    if txn.kind in BY_KIND:
        return BY_KIND[txn.kind], f"kind: {txn.kind}"

    if txn.kind == "income":
        d = txn.description.upper()
        if txn.source_kind == "INTEREST":
            return "Interest", "line: interest credit"
        if "SALARY" in d or "BONUS" in d:
            return "Salary", "description: salary/bonus"
        return "Other income", "kind: income"

    # expense
    if txn.source_kind in BY_SOURCE_KIND:
        return BY_SOURCE_KIND[txn.source_kind], f"line: {txn.source_kind}"
    if txn.merchant in MERCHANTS:
        return MERCHANTS[txn.merchant], f"merchant: {txn.merchant}"
    if txn.source_kind == "IMPS" and "RENT" in txn.description.upper():
        return "Rent", "description: rent"
    if txn.original_label in CARD_LABELS:
        return CARD_LABELS[txn.original_label], f"card label: {txn.original_label}"
    return "Other", "default"


def categorize(txn: Txn) -> tuple[str, str]:
    """Pick the category, and flag rows nothing recognised so a person looks at them."""
    category, why = auto_category(txn)
    if why == "default":
        txn.flag("needs_review", "no rule or card label matched; filed under Other")
    return category, why
