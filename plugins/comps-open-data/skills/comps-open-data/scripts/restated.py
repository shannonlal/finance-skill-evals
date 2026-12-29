"""Spot twelve-month totals that add restated numbers to original ones."""

from facts import tag_rows, usable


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
        for old in usable(tag_rows(company, row["tag"]), asof)
        if (old.get("start"), old["end"]) == (row["start"], row["end"])
        and old["filed"] < row["filed"]
        and old["val"] != row["val"]
    ]
    return max(earlier, key=lambda old: old["filed"])["val"] if earlier else None
