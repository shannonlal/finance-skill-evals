"""Downloading and caching, with SEC replaced by canned answers."""

import io
import json
import urllib.error
import urllib.request

import pytest
import sec_client
from sec_client import SecError, cached, contact, download, find_cik

URL = "https://data.sec.gov/example"
TICKERS = {"0": {"cik_str": 97476, "ticker": "TXN", "title": "TEXAS INSTRUMENTS INC"}}


@pytest.fixture
def sec(monkeypatch):
    """Queue answers for SEC to give. Returns the queue and the requests made."""
    answers, requests = [], []

    def urlopen(request, timeout):
        requests.append(request)
        answer = answers.pop(0)
        if isinstance(answer, int):
            raise urllib.error.HTTPError(request.full_url, answer, "", {}, None)
        return io.BytesIO(json.dumps(answer).encode())

    monkeypatch.setenv("SEC_USER_AGENT", "Test Person test@example.com")
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(sec_client.time, "sleep", lambda seconds: None)
    return answers, requests


@pytest.mark.parametrize("value", [None, "", "Name only", "name@example.com"])
def test_missing_contact_details_say_what_to_set(monkeypatch, value):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    if value is not None:
        monkeypatch.setenv("SEC_USER_AGENT", value)
    with pytest.raises(SecError, match="SEC_USER_AGENT"):
        contact()


def test_contact_details_are_sent(sec):
    sec[0].append({"ok": 1})
    download(URL)
    assert sec[1][0].get_header("User-agent") == "Test Person test@example.com"


def test_a_busy_server_is_tried_again(sec):
    sec[0].extend([503, 429, {"ok": 1}])
    assert json.loads(download(URL)) == {"ok": 1}


def test_a_refusal_is_not_tried_again(sec):
    sec[0].append(403)
    with pytest.raises(SecError, match="403"):
        download(URL)
    assert len(sec[1]) == 1


def test_it_gives_up_with_a_clear_error(sec):
    sec[0].extend([503] * 4)
    with pytest.raises(SecError, match="after 4 tries"):
        download(URL)


def test_a_copy_saved_after_the_as_of_date_is_reused(sec, tmp_path):
    (tmp_path / "x_2026-10-05.json").write_text('{"saved": 1}')
    assert cached(URL, "x", "2026-09-30", tmp_path) == {"saved": 1}
    assert sec[1] == []


def test_a_copy_saved_on_or_before_the_as_of_date_is_replaced(sec, tmp_path):
    (tmp_path / "x_2026-09-30.json").write_text('{"saved": 1}')
    sec[0].append({"fresh": 1})
    assert cached(URL, "x", "2026-09-30", tmp_path) == {"fresh": 1}


def test_an_unknown_ticker_is_named_in_the_error(sec, tmp_path):
    sec[0].append(TICKERS)
    with pytest.raises(SecError, match="NOPE"):
        find_cik("NOPE", "2026-09-30", tmp_path)
