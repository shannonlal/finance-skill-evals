"""One company's reported figures, each with the filing behind it."""

from facts import by_date, by_period, tag_rows
from ltm import SLACK_DAYS, days_between, ltm_parts, total
from restated import mixed_basis
from tags import BALANCE_LINES, LTM_FIGURES, OVERLAP_ONLY, REQUIRED_LINES, TAG_NOTES

MAX_AGE_DAYS = 200
RECENT_DAYS = 400
SOURCE_FIELDS = ("sign", "tag", "start", "end", "val", "form", "filed", "accn")


def period_end(company: dict, asof: str) -> str:
    """The end of the latest period with revenue. Raises if it is suspiciously old."""
    ends = _reported_ends(company, "revenue", asof)
    if not ends:
        raise LookupError(f"revenue: nothing filed by {asof} under the tags we know")
    latest = max(ends)
    if days_between(latest, asof) > MAX_AGE_DAYS:
        raise LookupError(
            f"revenue: latest period ends {latest}, too old for {asof}. "
            "The company may have changed tags"
        )
    return latest


def prior_end(company: dict, end: str, asof: str) -> str:
    """The matching period end one year before `end`."""
    ends = [
        e
        for e in _reported_ends(company, "revenue", asof)
        if abs(days_between(e, end) - 364) <= SLACK_DAYS
    ]
    if not ends:
        raise LookupError(f"revenue: no period ending a year before {end}, filed by {asof}")
    return min(ends, key=lambda e: abs(days_between(e, end) - 364))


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
            problems = _disagreement(company, way, parts, (end, asof))
            problems += filter(None, (mixed_basis(company, part, asof) for part in parts))
            warning = {"warning": f"{figure}: {'. '.join(problems)}"} if problems else {}
            return _total(parts) | warning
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
    missing = {tag: rows for tag, rows in history.items() if tag not in found}
    if used:
        notes = [TAG_NOTES[tag] for tag in used if tag in TAG_NOTES]
        result |= {"note": "; ".join(notes)} if notes else {}
        return result | _disappeared(line, {t: r for t, r in missing.items() if t in used}, end)
    if line in REQUIRED_LINES:
        raise LookupError(f"{line}: nothing on {end}, filed by {asof}")
    result["last_seen"] = [_source(rows[max(rows)]) for rows in missing.values() if rows]
    return result | _disappeared(line, missing, end)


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


def recently_reported(company: dict, figure: str, end: str, asof: str) -> bool:
    """Whether any tag for a twelve-month figure was used in the year or so to `end`."""
    ends = _reported_ends(company, figure, asof)
    return any(0 <= days_between(date, end) <= RECENT_DAYS for date in ends)


def _disappeared(line, missing, end):
    """A warning if a tag that is missing on `end` had a value not long before."""
    recent = [
        row
        for rows in missing.values()
        for date, row in rows.items()
        if row["val"] > 0 and 0 < days_between(date, end) <= RECENT_DAYS
    ]
    if not recent:
        return {}
    last = max(recent, key=lambda row: row["end"])
    return {
        "warning": f"{line}: {last['tag']} was {last['val']:,} on {last['end']} but is missing "
        f"on {end}. The company has probably changed tags, so check the filing"
    }


def _disagreement(company, way, parts, when):
    """What to say if another tag for the same idea gives a different total."""
    others = []
    for tags, part in zip(way, parts, strict=True):
        used = {row["tag"] for row in part}
        for tag in (tag for tag in tags if tag not in used):
            try:
                other = total(ltm_parts(tag_rows(company, tag), *when))
            except LookupError:
                continue  # Not reported for these periods, so there is nothing to compare.
            if other != total(part):
                names = " and ".join(sorted(used))
                others.append(f"{names} is {total(part):,} but {tag} is {other:,}")
    return [f"{'; '.join(others)}. Check which one the filing uses"] if others else []


def _single_tag(company, tags, end, asof):
    problems = []
    for tag in tags:
        try:
            return ltm_parts(tag_rows(company, tag), end, asof)
        except LookupError as error:
            problems.append(f"{tag}: {error}")
    raise LookupError("; ".join(problems))


def _mixed_tags(company, tags, end, asof):
    try:
        return _single_tag(company, tags, end, asof)
    except LookupError:
        if len(tags) == 1:
            raise
        rows = [row for tag in tags for row in tag_rows(company, tag)]
        return ltm_parts(rows, end, asof)


def _total(parts):
    return {
        "value": sum(total(part) for part in parts),
        "mixed_tags": any(len({row["tag"] for row in part}) > 1 for part in parts),
        "sources": [_source(row) for part in parts for row in part],
    }


def _reported_ends(company, figure, asof):
    tags = [tag for way in LTM_FIGURES[figure] for part in way for tag in part]
    return {end for tag in tags for _, end in by_period(tag_rows(company, tag), asof)}


def _source(row):
    return {field: row[field] for field in SOURCE_FIELDS if field in row}
