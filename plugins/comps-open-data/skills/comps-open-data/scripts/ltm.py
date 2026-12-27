"""Last-twelve-month (LTM) maths: full year + this year to date - last year to date."""

import datetime as dt

from facts import by_period

YEAR_DAYS = range(350, 381)
# Many companies end their year on a weekday, so matching dates move by up to a week.
SLACK_DAYS = 8
# How each row from ltm_parts counts towards the total.
SIGNS = (1, 1, -1)


def ltm(rows: list[dict], end: str, asof: str) -> int:
    """The total for the twelve months to `end`, as known on `asof`."""
    parts = ltm_parts(rows, end, asof)
    return sum(sign * row["val"] for sign, row in zip(SIGNS, parts, strict=False))


def ltm_parts(rows: list[dict], end: str, asof: str) -> list[dict]:
    """The rows behind the total: [year], or [year, this year to date, last year to date]."""
    periods = list(by_period(rows, asof).values())
    year = _latest_year(periods, end, asof)
    if year["end"] == end:
        return [year]
    this = _this_year_to_date(periods, year, end, asof)
    return [year, this, _last_year_to_date(periods, year, this, asof)]


def _latest_year(periods, end, asof):
    years = [r for r in periods if _days(r["start"], r["end"]) in YEAR_DAYS and r["end"] <= end]
    if not years:
        raise LookupError(f"no full year ending by {end}, filed by {asof}")
    return max(years, key=lambda r: r["end"])


def _this_year_to_date(periods, year, end, asof):
    for row in periods:
        if row["end"] == end and 0 < _days(year["end"], row["start"]) <= SLACK_DAYS:
            return row
    raise LookupError(
        f"latest full year ends {year['end']}, and no year to date follows it to {end}, "
        f"filed by {asof}"
    )


def _last_year_to_date(periods, year, this, asof):
    length = _days(this["start"], this["end"])
    for row in periods:
        same_start = abs(_days(year["start"], row["start"])) <= SLACK_DAYS
        if same_start and abs(_days(row["start"], row["end"]) - length) <= SLACK_DAYS:
            return row
    raise LookupError(
        f"nothing for the year before to compare with {this['start']} to {this['end']}, "
        f"filed by {asof}"
    )


def _days(start, end):
    return (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days
