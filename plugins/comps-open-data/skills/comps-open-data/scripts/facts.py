"""Pick the right reported figure out of SEC's company facts."""

FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A"}


def tag_rows(company: dict, tag: str, taxonomy: str = "us-gaap", unit: str = "USD") -> list[dict]:
    """Every value reported under one tag, each marked with that tag."""
    units = company.get("facts", {}).get(taxonomy, {}).get(tag, {}).get("units", {})
    return [row | {"tag": tag} for row in units.get(unit, [])]


def by_period(rows: list[dict], asof: str) -> dict[tuple[str, str], dict]:
    """The figure to use for each (start, end), such as a quarter's revenue."""
    return _latest_filed([r for r in rows if "start" in r], asof, lambda r: (r["start"], r["end"]))


def by_date(rows: list[dict], asof: str) -> dict[str, dict]:
    """The figure to use for each single date, such as cash at quarter end."""
    return _latest_filed([r for r in rows if "start" not in r], asof, lambda r: r["end"])


def _latest_filed(rows, asof, key):
    chosen = {}
    for row in rows:
        if row["filed"] > asof or row["form"] not in FORMS:
            continue
        current = chosen.get(key(row))
        # On a tie the first row stays, so callers list their preferred tag first.
        if current is None or _filing_order(row) > _filing_order(current):
            chosen[key(row)] = row
    return chosen


def _filing_order(row):
    return row["filed"], row.get("accn", "")
