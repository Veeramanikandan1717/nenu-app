"""Pull a merchant name out of a bank description, and make names comparable.

Bank descriptions come in about ten shapes, e.g.
    UPI-TEA POINT-teapoint@okbank-308160728619
    UPI/DR/769755166233/DAILYBASKET/mtbpay/groceries
    POS 459100XXXXXX1234 QUICKCAB RIDES
    NEFT CR-EXAMPLE SOFTWARE PVT LTD-SALARY DEC 2025-N522798622
and the same shop is spelled several ways (TEA POINT / TEAPOINT / Tea Point,
FRESH MART / FRESHMART STORE 12, PHARMACYPLUS 044). `canonical()` turns all
of those into one display name.
"""

import re

# (pattern, channel, how to get the name). Order matters: first match wins.
_BANK_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^REV-UPI/[^/]*/(?P<name>[^/]+)/", re.I), "REV"),
    (re.compile(r"^UPI/(?:DR|CR)/[^/]*/(?P<name>[^/]+)/", re.I), "UPI"),
    (re.compile(r"^UPI-(?P<name>.+?)-[^-\s]+@[^-\s]+-\d+$", re.I), "UPI"),
    (re.compile(r"^POS \S+ (?P<name>.+)$", re.I), "POS"),
    (re.compile(r"^NEFT CR-(?P<name>[^-]+)-", re.I), "NEFT"),
    (re.compile(r"^IMPS-\d+-(?P<name>[^-]+)-", re.I), "IMPS"),
    (re.compile(r"^ACH D-\s*(?P<name>[^-]+)-", re.I), "ACH"),
]

_FIXED: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"^ATM WDL", re.I), "ATM", "ATM withdrawal"),
    (re.compile(r"^BILLPAY DR-.*CREDIT CARD", re.I), "BILLPAY", "Credit card bill"),
    (re.compile(r"^TRF (TO|FROM) OWN A/C", re.I), "TRF", "Own account"),
    (re.compile(r"^SMS ALERT CHARGES", re.I), "CHARGES", "Bank charges"),
    (re.compile(r"^INTEREST CREDIT", re.I), "INTEREST", "Bank interest"),
]

# Spellings that cleaning alone cannot join, and preferred display names.
# Keyed by the squashed name (lower case, letters and digits only).
_ALIASES = {
    "teapoint": "Tea Point",
    "dailybasket": "Daily Basket",
    "freshmart": "Fresh Mart",
    "quickcab": "QuickCab",
    "quickcabrides": "QuickCab",
    "pharmacyplus": "Pharmacy Plus",
    "brewroom": "Brew Room Cafe",
    "brewroomcafe": "Brew Room Cafe",
    "homekartonline": "HomeKart Online",
    "examplesoftwarepvtltd": "Example Software",
    "indexgrowmutualfund": "IndexGrow Mutual Fund",
    "payzipwallet": "PayZip Wallet",
    "paymentreceivedthankyou": "Card payment received",
    "stayinnhotels": "StayInn Hotels",
    "fitzonegym": "FitZone Gym",
    "talkmobilerecharge": "TalkMobile Recharge",
    "learnhubcourses": "LearnHub Courses",
    "aquawaterandmaintenance": "Aqua Water & Maintenance",
}

# Trailing store / branch / order numbers: 'FRESHMART STORE 12', 'PHARMACYPLUS 044', 'HOMEKART ONLINE *40206'
_TRAILING_CODE = re.compile(r"(\s+(STORE|BRANCH|OUTLET)\s*\d+|\s*\*\s*\w+|\s+\d+)$", re.I)


def squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def canonical(name: str) -> str:
    """'FRESHMART STORE 12' -> 'Fresh Mart'; 'K COLLEAGUE' -> 'K Colleague'."""
    cleaned = name.strip()
    while True:  # strip repeated trailing codes
        stripped = _TRAILING_CODE.sub("", cleaned).strip()
        if stripped == cleaned or not stripped:
            break
        cleaned = stripped
    key = squash(cleaned)
    if key in _ALIASES:
        return _ALIASES[key]
    return " ".join(w if any(c.isdigit() for c in w) else w.capitalize() for w in cleaned.split())


def parse_bank_description(description: str) -> tuple[str, str]:
    """Returns (channel, merchant display name)."""
    d = description.strip()
    for pattern, channel, name in _FIXED:
        if pattern.match(d):
            return channel, name
    for pattern, channel in _BANK_PATTERNS:
        m = pattern.match(d)
        if m:
            return channel, canonical(m.group("name"))
    return "OTHER", canonical(d)
