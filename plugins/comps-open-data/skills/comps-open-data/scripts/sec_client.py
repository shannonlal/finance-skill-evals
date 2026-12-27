"""Download company data from SEC EDGAR and keep a dated copy."""

import datetime as dt
import functools
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
TRIES = 4
PAUSE_SECONDS = 0.2  # SEC allows at most 10 requests a second.
# SEC dates filings in US Eastern time. A fixed offset avoids needing time zone data.
EASTERN = dt.timezone(dt.timedelta(hours=-5))


class SecError(Exception):
    """SEC data could not be fetched. The message says what to do."""


def contact() -> str:
    """The name and email SEC asks for with every request."""
    value = os.environ.get("SEC_USER_AGENT", "").strip()
    if not re.fullmatch(r"\S.* \S+@\S+\.\S+", value):
        raise SecError(
            "SEC asks for a name and email with every request. "
            'Set them first: export SEC_USER_AGENT="Your Name you@example.com"'
        )
    try:
        value.encode("latin-1")
    except UnicodeEncodeError as error:
        raise SecError(
            f"SEC_USER_AGENT has a character that cannot be sent: {value[error.start]}. "
            "Use plain letters"
        ) from error
    return value


def download(url: str) -> bytes:
    """Fetch a page, trying again if SEC is busy or the connection drops."""
    request = urllib.request.Request(url, headers={"User-Agent": contact()})
    problem = None
    for attempt in range(TRIES):
        time.sleep(PAUSE_SECONDS if attempt == 0 else 2**attempt)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise SecError(_refused(url, error.code)) from error
            problem = error
        except (OSError, http.client.HTTPException) as error:
            problem = error
    raise SecError(
        f"No answer from {url} after {TRIES} tries ({problem}). "
        "Check that this session is allowed to use the network. No figures were returned"
    ) from problem


def cached(url: str, name: str, asof: str, cache: Path) -> dict:
    """A saved copy if it was downloaded after `asof`, otherwise a fresh one."""
    # An older copy may be missing filings made before the as-of date.
    copies = {path.stem.removeprefix(f"{name}_"): path for path in cache.glob(f"{name}_*.json")}
    if copies and max(copies) > asof:
        path = copies[max(copies)]
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise SecError(f"The saved copy {path} cannot be read. Delete it to retry") from error
    body = download(url)
    try:
        data = json.loads(body)
    except ValueError as error:
        raise SecError(f"{url} did not return JSON. Try again later") from error
    _save(body, name, cache)
    return data


def find_cik(ticker: str, asof: str, cache: Path) -> int:
    """The number SEC uses to identify a company."""
    wanted = ticker.upper().replace(".", "-")
    # SEC only lists current tickers, so an old copy may lack a new one. Then get today's.
    yesterday = (_today() - dt.timedelta(days=1)).isoformat()
    for saved_after in (asof, yesterday):
        for company in _tickers(saved_after, cache).values():
            if company["ticker"] == wanted:
                return company["cik_str"]
    raise SecError(f"{ticker} is not in SEC's ticker list. Check the spelling")


def load_company(ticker: str, asof: str, cache: Path) -> dict:
    """Everything SEC has on file for one company, in its company facts format."""
    cik = find_cik(ticker, asof, cache)
    return cached(FACTS_URL.format(cik=cik), f"CIK{cik:010d}", asof, cache)


@functools.cache
def _tickers(asof, cache):
    # A copy saved today is not reused for an as-of date of today, so keep it for this run.
    return cached(TICKERS_URL, "tickers", asof, cache)


def _save(body, name, cache):
    partial = cache / f"{name}.partial"
    try:
        cache.mkdir(parents=True, exist_ok=True)
        partial.write_bytes(body)
        partial.replace(cache / f"{name}_{_today()}.json")
    except OSError as error:
        raise SecError(
            f"Cannot save to {cache} ({error}). Choose another folder with --cache"
        ) from error


def _today():
    return dt.datetime.now(EASTERN).date()


def _refused(url, code):
    if code == 403:
        return (
            f"SEC refused {url} (403). Check that SEC_USER_AGENT is a real name and email, "
            "and that this session is allowed to reach sec.gov"
        )
    return f"SEC has nothing at {url} ({code})"
