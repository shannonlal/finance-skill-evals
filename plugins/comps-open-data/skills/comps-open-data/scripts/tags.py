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
    # TXN, ADI and AMAT use the second tag.
    "cost_of_revenue": [[["CostOfRevenue", "CostOfGoodsAndServicesSold"]]],
    "gross_profit": [[["GrossProfit"]]],
    "operating_income": [[["OperatingIncomeLoss"]]],
    "net_income": [[["NetIncomeLoss"]]],
    "d_and_a": [
        [["DepreciationDepletionAndAmortization"]],
        # AMAT, 10-Q filed 2026-08-20.
        [["DepreciationAndAmortization"]],
        [
            ["Depreciation"],
            # TXN moved from the second tag to the first in its 10-Q filed 2026-07-24.
            ["AmortizationOfIntangibleAssets", "CapitalizedComputerSoftwareAmortization1"],
        ],
    ],
}

# Left out without an error when a company does not report them.
OPTIONAL_FIGURES = {"cost_of_revenue"}

# line -> choices, best first. The first choice with any tag reported is used, and every tag
# in it is listed. Tags reported under the other choices go in "overlaps", not in the line.
BALANCE_LINES = {
    "cash": [["CashAndCashEquivalentsAtCarryingValue"]],
    "short_term_investments": [
        ["ShortTermInvestments"],
        # ADI, 10-Q filed 2026-08-19.
        ["AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
        ["MarketableSecuritiesCurrent"],
    ],
    "short_term_debt": [
        # DebtCurrent is the whole line, so it already includes the two below.
        ["DebtCurrent"],
        # NXPI reports its $2 billion borrowing limit as CommercialPaper, not an amount owed.
        ["LongTermDebtCurrent", "CommercialPaper"],
    ],
    "long_term_debt": [
        ["LongTermDebtNoncurrent"],
        # NXPI, 10-Q filed 2026-07-28. Its 10-K uses the tag above.
        ["LongTermDebtAndCapitalLeaseObligations"],
        # Often includes LongTermDebtCurrent, so it is the last resort.
        ["LongTermDebt"],
    ],
    "minority_interest": [["MinorityInterest"]],
}

# Tags never used for a line, but shown in its "overlaps" when reported.
OVERLAP_ONLY = {
    "short_term_debt": ["LongTermDebtAndCapitalLeaseObligationsCurrent", "ShortTermBorrowings"],
}

# Said in the output whenever the tag is used.
TAG_NOTES = {
    "LongTermDebt": "LongTermDebt may include the current part, also in short_term_debt",
}

# Lines every company must have. The others may not apply, so they can be "not_found".
REQUIRED_LINES = {"cash"}
