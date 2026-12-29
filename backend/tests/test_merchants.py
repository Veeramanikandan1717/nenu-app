import pytest

from app.importers.merchants import canonical, parse_bank_description


@pytest.mark.parametrize(
    "description, channel, merchant",
    [
        ("UPI-TEA POINT-teapoint@okbank-308160728619", "UPI", "Tea Point"),
        ("UPI-TEAPOINT-teapoint@okbank-258266265422", "UPI", "Tea Point"),
        ("UPI/DR/997985923277/Tea Point/yespay/NA", "UPI", "Tea Point"),
        ("POS 459100XXXXXX1234 TEAPOINT", "POS", "Tea Point"),
        ("UPI-FRESHMART STORE 12-freshmartsto@okbank-122009157311", "UPI", "Fresh Mart"),
        ("UPI/DR/895977718594/PHARMACYPLUS 044/mtbpay/payment", "UPI", "Pharmacy Plus"),
        ("POS 459100XXXXXX1234 QUICKCAB RIDES", "POS", "QuickCab"),
        ("UPI/DR/656933536447/BREWROOM/mtbpay/food", "UPI", "Brew Room Cafe"),
        ("UPI/CR/486559686957/P FRIEND/okbank/dinner", "UPI", "P Friend"),
        ("NEFT CR-EXAMPLE SOFTWARE PVT LTD-SALARY DEC 2025-N522798622", "NEFT", "Example Software"),
        ("IMPS-938629908110-R LANDLORD-RENT DEC 2025", "IMPS", "R Landlord"),
        ("ACH D- INDEXGROW MUTUAL FUND-SIP-00998877", "ACH", "IndexGrow Mutual Fund"),
        ("ACH D- SECURE LIFE INSURANCE-POLICY 551020", "ACH", "Secure Life Insurance"),
        ("REV-UPI/436896166284/FUEL STATION 21/PAYMENT FAILED", "REV", "Fuel Station"),
        ("ATM WDL 007731 LAKE VIEW", "ATM", "ATM withdrawal"),
        ("BILLPAY DR-MTB CREDIT CARD XX7788", "BILLPAY", "Credit card bill"),
        ("TRF TO OWN A/C XX5521", "TRF", "Own account"),
        ("SMS ALERT CHARGES INCL GST", "CHARGES", "Bank charges"),
        ("INTEREST CREDIT", "INTEREST", "Bank interest"),
    ],
)
def test_bank_descriptions(description, channel, merchant):
    assert parse_bank_description(description) == (channel, merchant)


@pytest.mark.parametrize(
    "raw, name",
    [("HOMEKART ONLINE *40206", "HomeKart Online"), ("FRESH MART", "Fresh Mart"), ("QUICKCAB", "QuickCab"),
     ("PAYMENT RECEIVED - THANK YOU", "Card payment received"), ("SPICE GARDEN RESTAURANT", "Spice Garden Restaurant")],
)  # fmt: skip
def test_card_merchants(raw, name):
    assert canonical(raw) == name
