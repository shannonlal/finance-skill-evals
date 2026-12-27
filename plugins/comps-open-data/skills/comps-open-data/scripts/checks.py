"""Compare one company's figures with each other and describe what does not agree.

Sums here are only for comparing. They appear in warnings, never as figures.
"""


def company_warnings(company: dict) -> list[str]:
    """Every warning for one company, ready to print."""
    lines = company.get("balance_sheet", {})
    warnings = [line["warning"] for line in lines.values() if "warning" in line]
    warnings += _only_overlaps(lines)
    warnings += _short_term_borrowings(lines.get("short_term_debt"))
    for period in ("ltm", "prior_ltm"):
        figures = company.get(period, {})
        warnings += [f"{period} {f['warning']}" for f in figures.values() if "warning" in f]
        warnings += _gross_profit(period, figures)
    return warnings


def _only_overlaps(lines):
    return [
        f"{name}: not found, but {row['tag']} is {row['val']:,}. "
        "Check the balance sheet in the filing"
        for name, line in lines.items()
        if line["status"] == "not_found"
        for row in line["overlaps"]
        if row["val"]
    ]


def _short_term_borrowings(line):
    """Companies use this tag for all short-term debt or for only part of it."""
    if line is None or line["status"] == "not_found":
        return []
    listed = {row["tag"]: row["val"] for row in line["lines"]}
    borrowings = {row["tag"]: row["val"] for row in line["overlaps"]}.get("ShortTermBorrowings")
    total = sum(listed.values())
    # DebtCurrent is already the whole line.
    if borrowings is None or "DebtCurrent" in listed or borrowings in (total, *listed.values()):
        return []
    return [
        f"short_term_debt: the lines found come to {total:,}, but ShortTermBorrowings is "
        f"{borrowings:,}. Check the balance sheet in the filing"
    ]


def _gross_profit(period, figures):
    names = ("revenue", "cost_of_revenue", "gross_profit")
    if any(name not in figures for name in names):
        return []
    revenue, cost, reported = (figures[name]["value"] for name in names)
    if revenue - cost == reported:
        return []
    return [
        f"{period} gross_profit: reported as {reported:,}, but revenue minus cost of revenue is "
        f"{revenue - cost:,}. Check the income statement in the filing"
    ]
