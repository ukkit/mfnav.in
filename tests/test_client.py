"""Offline tests: a fake urlopen, so the suite never touches the live API."""

import io
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mfnav import Client, MfnavError, paginate  # noqa: E402

calls: list[str] = []


def fake_urlopen(payloads):
    """Serve `payloads` in order, recording each requested URL."""
    queue = list(payloads)

    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.close()
            return False

    def urlopen(request, timeout=None):
        calls.append(request.full_url)
        return Response(json.dumps(queue.pop(0)).encode())

    return urlopen


def run(payloads, fn):
    calls.clear()
    real = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen(payloads)
    try:
        return fn(Client())
    finally:
        urllib.request.urlopen = real


def test_isin_and_scheme_code_hit_the_same_path():
    run([{}], lambda c: c.fund(122639))
    assert calls == ["https://mfnav.in/api/funds/122639"]
    run([{}], lambda c: c.fund("INF879O01027"))
    assert calls == ["https://mfnav.in/api/funds/INF879O01027"]


def test_none_params_are_dropped_and_dates_pass_through():
    run([{}], lambda c: c.nav_history(1, start_date="2026-01-01"))
    assert calls == [
        "https://mfnav.in/api/nav/1?start_date=2026-01-01&page=1&page_size=250"
    ]


def test_navs_on_defaults_to_the_latest_date_endpoint():
    run([{}], lambda c: c.navs_on())
    assert calls == ["https://mfnav.in/api/date?page=1&page_size=250"]


def test_paginate_walks_until_total_is_reached():
    pages = [
        {"data": [{"n": 1}, {"n": 2}], "total": 3},
        {"data": [{"n": 3}], "total": 3},
    ]
    rows = run(pages, lambda c: list(paginate(c.nav_history, 1, page_size=2)))
    assert [r["n"] for r in rows] == [1, 2, 3]
    assert len(calls) == 2


def test_paginate_stops_on_an_empty_page_even_if_total_lies():
    pages = [{"results": [{"n": 1}], "total": 99}, {"results": [], "total": 99}]
    rows = run(pages, lambda c: list(paginate(c.search, "x", page_size=1)))
    assert rows == [{"n": 1}]


def test_http_error_becomes_mfnaverror_with_the_api_detail():
    real = urllib.request.urlopen

    def raising(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 404, "Not Found", {}, io.BytesIO(b'{"detail":"Unknown scheme_code"}')
        )

    urllib.request.urlopen = raising
    try:
        Client().fund(999999999)
    except MfnavError as error:
        assert (error.status, error.detail) == (404, "Unknown scheme_code")
    else:
        raise AssertionError("expected MfnavError")
    finally:
        urllib.request.urlopen = real


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
