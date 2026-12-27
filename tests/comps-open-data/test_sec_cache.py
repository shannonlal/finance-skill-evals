"""Saved copies that are damaged, out of date or cannot be written."""

import json
import urllib.request

import pytest
import sec_client
from sec_client import SecError, cached, contact, find_cik

URL = "https://data.sec.gov/example"
ASOF = "2026-09-30"


def ticker_list(ticker, cik):
    return json.dumps({"0": {"cik_str": cik, "ticker": ticker, "title": "MADE UP"}})


def test_a_damaged_copy_is_named_in_the_error(tmp_path):
    (tmp_path / "x_2026-10-05.json").write_text('{"cut off')
    with pytest.raises(SecError, match="x_2026-10-05.json"):
        cached(URL, "x", ASOF, tmp_path)


def test_a_folder_that_cannot_be_written_is_a_clear_error(monkeypatch, tmp_path):
    monkeypatch.setattr(sec_client, "download", lambda url: b"{}")
    blocked = tmp_path / "file"
    blocked.write_text("not a folder")
    with pytest.raises(SecError, match="--cache"):
        cached(URL, "x", ASOF, blocked)


def test_a_new_ticker_is_looked_up_in_a_fresh_list(monkeypatch, tmp_path):
    (tmp_path / "tickers_2026-10-05.json").write_text(ticker_list("OLD", 5))
    monkeypatch.setattr(sec_client, "download", lambda url: ticker_list("NEW", 6).encode())
    assert find_cik("OLD", ASOF, tmp_path) == 5
    assert find_cik("NEW", ASOF, tmp_path) == 6


def test_a_name_that_cannot_be_sent_says_what_to_change(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Łukasz Example test@example.com")
    monkeypatch.setattr(urllib.request, "urlopen", None)
    with pytest.raises(SecError, match="SEC_USER_AGENT"):
        contact()
