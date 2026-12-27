"""Which SEC tags to try for each figure. Data only, no logic."""

# figure -> ways to get it, best first.
# A way is a list of parts that are added up. A part is a list of tags for the same idea.
LTM_FIGURES = {
    "revenue": [
        [
            [
                "RevenueFromContractWithCustomerExcludingAssessedTax",
                "Revenues",
            ]
        ]
    ],
    "gross_profit": [[["GrossProfit"]]],
    "operating_income": [[["OperatingIncomeLoss"]]],
    "net_income": [[["NetIncomeLoss"]]],
    "d_and_a": [
        [["DepreciationDepletionAndAmortization"]],
        [
            ["Depreciation"],
            # TXN moved from the second tag to the first in its 10-Q filed 2026-07-24.
            ["AmortizationOfIntangibleAssets", "CapitalizedComputerSoftwareAmortization1"],
        ],
    ],
}

# Every tag found is listed as its own line. Nothing is added up, because some tags overlap.
BALANCE_LINES = {
    "cash": ["CashAndCashEquivalentsAtCarryingValue"],
    "short_term_investments": ["ShortTermInvestments", "MarketableSecuritiesCurrent"],
    "debt": [
        # LongTermDebt often includes LongTermDebtCurrent. DebtCurrent can include
        # LongTermDebtCurrent, CommercialPaper and ShortTermBorrowings.
        "LongTermDebtNoncurrent",
        "LongTermDebtCurrent",
        "LongTermDebt",
        "DebtCurrent",
        "ShortTermBorrowings",
        "CommercialPaper",
    ],
    "minority_interest": ["MinorityInterest"],
}

# Lines every company must have. The others may not apply, so they can be "not_found".
REQUIRED_LINES = {"cash"}
