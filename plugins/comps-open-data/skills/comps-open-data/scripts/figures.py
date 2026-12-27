"""One company's reported figures, each with the filing behind it."""

import datetime as dt

from facts import by_date, by_period, tag_rows
from ltm import SIGNS, ltm, ltm_parts
from tags import BALANCE_LINES, LTM_FIGURES, OVERLAP_ONLY, REQUIRED_LINES, TAG_NOTES

MAX_AGE_DAYS = 200
RECENT_DAYS = 400
SOURCE_FIELDS = ("tag", "start", "end", "val", "form", "filed", "accn")


def period_end(company: dict, asof: str) -> str:
    """The end of the latest period with revenue. Raises if it is suspiciously old."""
    ends = _revenue_ends(company, asof)
    if not ends:
        raise LookupError(f"revenue: nothing filed by {asof} under the tags we know")
    if _days(max(ends), asof) > MAX_AGE_DAYS:
        raise LookupError(
            f"revenue: latest period ends {max(ends)}, too old for {asof}. "
            "The company may have changed tags"
        )
    return max(ends)


def prior_end(company: dict, end: str, asof: str) -> str:
    """The matching period end one year before `end`."""
    ends = [e for e in _revenue_ends(company, asof) if abs(_days(e, end) - 364) <= 8]
    if not ends:
        raise LookupError(f"revenue: no period ending a year before {end}, filed by {asof}")
    return min(ends, key=lambda e: abs(_days(e, end) - 364))


def ltm_figure(company: dict, figure: str, end: str, asof: str) -> dict:
    """A twelve-month total and its sources. Mixes tags only if no single tag works."""
    problems = []
    for find_part in (_single_tag, _mixed_tags):
        for way in LTM_FIGURES[figure]:
            try:
                parts = [find_part(company, tags, end, asof) for tags in way]
            except LookupError as error:
                problems.append(str(error))
                continue
            return _total(parts, end, asof)
    raise LookupError(f"{figure}: " + "; ".join(dict.fromkeys(problems)))


def balance_line(company: dict, line: str, end: str, asof: str) -> dict:
    """The tags to use for a line on `end`, never added up, and any that overlap them."""
    choices = BALANCE_LINES[line]
    tags = [tag for choice in choices for tag in choice] + OVERLAP_ONLY.get(line, [])
    history = {tag: by_date(tag_rows(company, tag), asof) for tag in tags}
    found = {tag: _source(rows[end]) for tag, rows in history.items() if end in rows}
    used = next((choice for choice in choices if any(tag in found for tag in choice)), [])
    result = {
        "status": "found" if used else "not_found",
        "lines": [found[tag] for tag in used if tag in found],
        "overlaps": [row for tag, row in found.items() if tag not in used],
    }
    if used:
        notes = [TAG_NOTES[tag] for tag in used if tag in TAG_NOTES]
        return result | ({"note": "; ".join(notes)} if notes else {})
    if line in REQUIRED_LINES:
        raise LookupError(f"{line}: nothing on {end}, filed by {asof}")
    result["last_seen"] = [
        _source(rows[max(rows)]) for tag, rows in history.items() if rows and tag not in found
    ]
    return result | _disappeared(line, history, end)


def share_count(company: dict, end: str, asof: str) -> dict:
    """The latest share count from a filing's cover page."""
    tag = "EntityCommonStockSharesOutstanding"
    rows = by_date(tag_rows(company, tag, "dei", "shares"), asof)
    if not rows or max(rows) < end:
        raise LookupError(
            f"shares: no count dated {end} or later, filed by {asof}. "
            "The company may have several share classes"
        )
    return _source(rows[max(rows)])


def _disappeared(line, history, end):
    """A warning if the line had a value not long before `end`."""
    recent = [
        row
        for rows in history.values()
        for date, row in rows.items()
        if row["val"] > 0 and 0 < _days(date, end) <= RECENT_DAYS
    ]
    if not recent:
        return {}
    last = max(recent, key=lambda row: row["end"])
    return {
        "warning": f"{line}: not found on {end}, but {last['tag']} was {last['val']:,} on "
        f"{last['end']}. The company has probably changed tags, so check the filing"
    }


def _single_tag(company, tags, end, asof):
    problems = []
    for tag in tags:
        rows = tag_rows(company, tag)
        try:
            ltm_parts(rows, end, asof)
        except LookupError as error:
            problems.append(f"{tag}: {error}")
        else:
            return rows
    raise LookupError("; ".join(problems))


def _mixed_tags(company, tags, end, asof):
    try:
        return _single_tag(company, tags, end, asof)
    except LookupError:
        if len(tags) == 1:
            raise
        rows = [row for tag in tags for row in tag_rows(company, tag)]
        ltm_parts(rows, end, asof)  # Raises if the tags together still leave a gap.
        return rows


def _total(parts, end, asof):
    sources = [ltm_parts(rows, end, asof) for rows in parts]
    return {
        "value": sum(ltm(rows, end, asof) for rows in parts),
        "mixed_tags": any(len({row["tag"] for row in part}) > 1 for part in sources),
        "sources": [
            {"sign": sign} | _source(row)
            for part in sources
            for sign, row in zip(SIGNS, part, strict=False)
        ],
    }


def _revenue_ends(company, asof):
    tags = [tag for way in LTM_FIGURES["revenue"] for part in way for tag in part]
    return {end for tag in tags for _, end in by_period(tag_rows(company, tag), asof)}


def _source(row):
    return {field: row[field] for field in SOURCE_FIELDS if field in row}


def _days(start, end):
    return (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days
