"""Spot twelve-month totals that add restated numbers to original ones."""

from facts import by_period, tag_rows


def mixed_basis(company: dict, part: list[dict], asof: str) -> str | None:
    """What to say if some of the rows from ltm_parts were restated and others were not."""
    changed, unchanged = [], []
    for row in part:
        period = f"{row['start']} to {row['end']}"
        before = _value_before(company, row, asof)
        if before is None:
            unchanged.append(period)
        else:
            changed.append(f"{period} changed from {before:,} to {row['val']:,}")
    if not changed or not unchanged:
        return None
    return (
        f"{' and '.join(changed)} in a later filing, but {' and '.join(unchanged)} did not. "
        "The parts may not be on the same basis. Check the filing"
    )


def _value_before(company, row, asof):
    """The last different value filed for the same tag and period, if there was one."""
    earlier = [
        old
        for old in tag_rows(company, row["tag"])
        if old["filed"] < row["filed"] and old["val"] != row["val"]
    ]
    before = by_period(earlier, asof).get((row["start"], row["end"]))
    return before["val"] if before else None
