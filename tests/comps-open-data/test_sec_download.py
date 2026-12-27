"""Dropped connections, bad answers and what gets saved."""

import io
import urllib.error
import urllib.request

import pytest
import sec_client
from sec_client import SecError, cached, download, find_cik

URL = "https://data.sec.gov/example"


@pytest.fixture
def answer(monkeypatch):
    """Make SEC give these answers in turn. An exception is raised, bytes are returned."""

    def queue(*answers):
        waiting = list(answers)

        def urlopen(request, timeout):
            item = waiting.pop(0)
            if isinstance(item, Exception):
                raise item
            return io.BytesIO(item)

        monkeypatch.setattr(urllib.request, "urlopen", urlopen)

    monkeypatch.setenv("SEC_USER_AGENT", "Test Person test@example.com")
    monkeypatch.setattr(sec_client.time, "sleep", lambda seconds: None)
    return queue


def test_a_dropped_connection_is_tried_again(answer):
    answer(ConnectionResetError(), b"ok")
    assert download(URL) == b"ok"


def test_no_network_says_to_check_access(answer):
    answer(*[urllib.error.URLError("no route")] * 4)
    with pytest.raises(SecError, match="allowed to use the network"):
        download(URL)


def test_a_page_that_is_not_json_is_an_error_and_is_not_saved(answer, tmp_path):
    answer(b"<html>busy</html>")
    with pytest.raises(SecError, match="JSON"):
        cached(URL, "x", "2026-09-30", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_a_download_is_saved_and_used_next_time(answer, tmp_path):
    answer(b'{"fresh": 1}')
    assert cached(URL, "x", "2026-09-30", tmp_path) == {"fresh": 1}
    assert cached(URL, "x", "2026-09-30", tmp_path) == {"fresh": 1}


def test_a_ticker_can_be_typed_with_a_dot_or_in_lowercase(answer, tmp_path):
    answer(b'{"0": {"cik_str": 5, "ticker": "AB-C", "title": "MADE UP"}}')
    assert find_cik("ab.c", "2026-09-30", tmp_path) == 5


def test_the_ticker_list_is_downloaded_once_for_several_companies(answer, tmp_path):
    answer(b'{"0": {"cik_str": 5, "ticker": "A"}, "1": {"cik_str": 6, "ticker": "B"}}')
    today = sec_client.dt.datetime.now(sec_client.EASTERN).date().isoformat()
    assert [find_cik(ticker, today, tmp_path) for ticker in ("A", "B")] == [5, 6]
