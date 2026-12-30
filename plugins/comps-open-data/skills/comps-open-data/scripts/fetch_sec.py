#!/usr/bin/env python3
"""Print companies' reported figures from SEC EDGAR as JSON, with the filing behind each.

Example: python3 fetch_sec.py TXN ADI --asof 2026-09-30
Returns 1 if anything is missing. Missing figures are named in "errors", never set to zero.
Figures to check against the filing are named in "warnings", which do not change the result.
"""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from checks import company_warnings
from figures import (
    balance_line,
    ltm_figure,
    period_end,
    prior_end,
    recently_reported,
    share_count,
)
from sec_client import SecError, load_company
from tags import BALANCE_LINES, LTM_FIGURES, OPTIONAL_FIGURES


def main(argv: list[str] | None = None) -> int:
    args = _arguments(argv)
    companies, errors = {}, []
    for ticker in dict.fromkeys(t.upper() for t in args.tickers):
        try:
            data = load_company(ticker, args.asof, args.cache)
            companies[ticker], problems = company_figures(data, args.asof)
        except (SecError, LookupError) as error:
            # The message for an unknown ticker already starts with it.
            problems = [str(error).removeprefix(f"{ticker} ")]
        errors += [f"{ticker} {problem}" for problem in problems]
    warnings = [
        f"{ticker} {warning}"
        for ticker, company in companies.items()
        for warning in company_warnings(company)
    ]
    output = {"asof": args.asof, "unit": "USD", "companies": companies}
    print(json.dumps(output | {"errors": errors, "warnings": warnings}, indent=2))
    for warning in warnings:
        print(f"WARNING {warning}", file=sys.stderr)
    for error in errors:
        print(f"ERROR {error}", file=sys.stderr)
    return 1 if errors else 0


def company_figures(data: dict, asof: str) -> tuple[dict, list[str]]:
    """Every figure that was found, and a message for each one that was not."""
    end = period_end(data, asof)
    result = {"name": data.get("entityName"), "cik": data.get("cik"), "period_end": end}
    result["ltm"], errors = _twelve_months(data, end, asof)
    try:
        before = prior_end(data, end, asof)
    except LookupError as error:
        errors.append(f"prior_ltm {error}")
    else:
        result["prior_period_end"] = before
        result["prior_ltm"], missing = _twelve_months(data, before, asof)
        errors += [f"prior_ltm {problem}" for problem in missing]
    result["balance_sheet"], missing = _collect(
        BALANCE_LINES, lambda line: balance_line(data, line, end, asof)
    )
    errors += missing
    try:
        result["shares"] = share_count(data, end, asof)
    except LookupError as error:
        errors.append(str(error))
    return result, errors


def _twelve_months(data, end, asof):
    # A company that never reports an optional figure is fine. One with a gap in it is not.
    names = [
        figure
        for figure in LTM_FIGURES
        if figure not in OPTIONAL_FIGURES or recently_reported(data, figure, end, asof)
    ]
    return _collect(names, lambda figure: ltm_figure(data, figure, end, asof))


def _collect(names, find):
    found, errors = {}, []
    for name in names:
        try:
            found[name] = find(name)
        except LookupError as error:
            errors.append(str(error))
    return found, errors


def _arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tickers", nargs="+", metavar="TICKER")
    parser.add_argument("--asof", required=True, type=_past_date, metavar="YYYY-MM-DD")
    parser.add_argument("--cache", default=Path("cache"), type=Path, help="folder for saved copies")
    return parser.parse_args(argv)


def _past_date(text):
    try:
        date = dt.date.fromisoformat(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"{text} is not a date like 2026-09-30") from error
    if date > dt.date.today():
        raise argparse.ArgumentTypeError(f"{text} is in the future")
    return date.isoformat()


if __name__ == "__main__":
    sys.exit(main())
