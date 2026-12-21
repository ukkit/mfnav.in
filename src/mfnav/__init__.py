"""Thin Python client for the mfnav.in API: Indian mutual fund NAV data from AMFI.

Wraps the public endpoints documented at https://mfnav.in/api-docs and holds no
logic of its own -- every value it returns comes straight from the API.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Iterator

__version__ = "2026.1221.1430"
__all__ = ["Client", "MfnavError", "paginate"]

BASE_URL = "https://mfnav.in"


class MfnavError(Exception):
    """An error response from the API. `status` is the HTTP status code."""

    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"{status}: {detail}")
        self.status = status
        self.detail = detail


class Client:
    """Client for the mfnav.in API. No API key, registration or paid tier.

    The default rate limit is per IP and published at https://mfnav.in/api-docs;
    this client does not retry, so handle MfnavError(status=429) yourself.
    """

    def __init__(self, base_url: str = BASE_URL, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _get(self, path: str, **params: Any) -> Any:
        query = {k: str(v) for k, v in params.items() if v is not None}
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": f"mfnav-python/{__version__}",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            body = error.read()
            try:
                detail = json.loads(body)["detail"]
            except Exception:
                detail = body.decode("utf-8", "replace").strip() or error.reason
            raise MfnavError(error.code, str(detail)) from None

    # --- schemes -----------------------------------------------------------

    def search(
        self,
        q: str | None = None,
        category: str | None = None,
        page: int = 1,
        page_size: int = 250,
    ) -> dict:
        """Search schemes by name fragment and/or category. `q` needs 2+ characters."""
        return self._get(
            "/api/funds/search", q=q, category=category, page=page, page_size=page_size
        )

    def fund(self, scheme_code_or_isin: int | str) -> dict:
        """One scheme's details, latest NAV, and computed metrics.

        Takes either an AMFI scheme code (122639) or an ISIN ("INF879O01027").
        The `daily_metrics` and `category_metrics` it returns are calculated by
        mfnav.in and are reserved: https://mfnav.in/terms
        """
        return self._get(f"/api/funds/{urllib.parse.quote(str(scheme_code_or_isin))}")

    def funds_by_plan(
        self, plan: str, option: str | None = None, page: int = 1, page_size: int = 250
    ) -> dict:
        """Schemes filtered by plan type ("direct", "regular"), optionally by option type."""
        path = f"/api/funds/{urllib.parse.quote(plan)}"
        if option is not None:
            path = f"{path}/{urllib.parse.quote(option)}"
        return self._get(path, page=page, page_size=page_size)

    # --- NAV history -------------------------------------------------------

    def nav_history(
        self,
        scheme_code_or_isin: int | str,
        start_date: Any = None,
        end_date: Any = None,
        page: int = 1,
        page_size: int = 250,
    ) -> dict:
        """NAV history for one scheme, newest first. Dates are ISO strings or date objects."""
        return self._get(
            f"/api/nav/{urllib.parse.quote(str(scheme_code_or_isin))}",
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size,
        )

    # --- date mode ---------------------------------------------------------

    def latest_date(self) -> str:
        """The most recent NAV date the API holds, as an ISO date string."""
        return self._get("/api/date/latest")["latest_nav_date"]

    def navs_on(self, nav_date: Any = None, page: int = 1, page_size: int = 250) -> dict:
        """Every scheme's NAV on one date. Defaults to the latest date available."""
        path = "/api/date" if nav_date is None else f"/api/date/{nav_date}"
        return self._get(path, page=page, page_size=page_size)

    # --- categories --------------------------------------------------------

    def categories(self) -> list[dict]:
        """Every SEBI sub-category, with its slug and scheme counts."""
        return self._get("/api/categories/")["results"]

    def category_funds(
        self,
        id_or_slug: int | str,
        active_only: bool = False,
        page: int = 1,
        page_size: int = 250,
    ) -> dict:
        """Schemes in one category, by numeric id or slug."""
        return self._get(
            f"/api/categories/{urllib.parse.quote(str(id_or_slug))}/funds",
            active_only=str(active_only).lower(),
            page=page,
            page_size=page_size,
        )


def paginate(method: Any, *args: Any, page_size: int = 250, **kwargs: Any) -> Iterator[dict]:
    """Yield every row across all pages of a paginated method.

        for row in paginate(client.nav_history, 122639):
            ...

    Stops when the rows seen reach the reported total, so a scheme that gains a
    row mid-walk is not chased forever.
    """
    page, seen = 1, 0
    while True:
        payload = method(*args, page=page, page_size=page_size, **kwargs)
        rows = payload.get("data") or payload.get("results") or []
        yield from rows
        seen += len(rows)
        if not rows or seen >= payload.get("total", 0):
            return
        page += 1
