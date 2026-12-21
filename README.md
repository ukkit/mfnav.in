# mfnav

[![PyPI](https://img.shields.io/pypi/v/mfnav)](https://pypi.org/project/mfnav/)
[![Python versions](https://img.shields.io/pypi/pyversions/mfnav)](https://pypi.org/project/mfnav/)
[![Licence](https://img.shields.io/pypi/l/mfnav)](https://github.com/ukkit/mfnav.in/blob/master/LICENSE)

Python client for the [mfnav.in](https://mfnav.in) API: daily NAV history for every
Indian mutual fund scheme published by AMFI, from April 2006 to today.

No API key, no registration, no paid tier. No dependencies beyond the standard library.

```bash
pip install mfnav
```

```python
from mfnav import Client, paginate

client = Client()

client.latest_date()                      # '2026-12-20'
client.search("parag parikh flexi")       # scheme codes, ISINs, categories
client.fund(122639)                       # details + latest NAV + computed metrics
client.fund("INF879O01027")               # the same scheme, by ISIN
client.nav_history(122639, start_date="2026-01-01")
client.navs_on("2026-12-18")              # every scheme's NAV on one date

for row in paginate(client.nav_history, 122639):
    print(row["nav_date"], row["nav"])    # the full history, page by page
```

## What this API has that others don't

- **ISIN lookup.** `client.fund("INF879O01027")` and `client.nav_history("INF879O01027")`
  work wherever a scheme code works, so you can go straight from a CAS statement or a
  broker export without a code mapping table.
- **Date mode.** `client.navs_on("2026-12-18")` returns *every* scheme's NAV on a given
  day — one request to value a whole portfolio on a date, instead of one request per fund.
- **Computed risk metrics.** `client.fund(code)` carries CAGR over 1/3/5/7/10 years and
  since inception, volatility, drawdown, risk-adjusted ratios (Sharpe, Sortino, Calmar)
  and tail risk (VaR, CVaR, skewness, kurtosis) — plus the same figures averaged across
  the scheme's SEBI sub-category and plan type, with the fund count behind each average.
- **An OpenAPI spec**, at [mfnav.in/openapi.json](https://mfnav.in/openapi.json).
- **Markdown representations for agents**: the home page and fund pages answer
  `Accept: text/markdown` with a Markdown version of the same URL, and the site publishes
  [llms.txt](https://mfnav.in/llms.txt).
- **Scheme metadata**: fund house, SEBI category and sub-category, plan and option type,
  launch and NFO close dates, fund structure, and AMFI average AUM.

## What it covers

Indian mutual fund NAV data as published by AMFI, and nothing else. There is no equity,
NSE/BSE, index or real-time price data here, and none is planned.

Full endpoint reference: [mfnav.in/api-docs](https://mfnav.in/api-docs), or
[docs/api.md](https://github.com/ukkit/mfnav.in/blob/master/docs/api.md) in this repo.

## Errors and rate limits

Any non-2xx response raises `MfnavError`, carrying the HTTP `status` and the API's own
`detail` string:

```python
from mfnav import Client, MfnavError

try:
    Client().fund(999999999)
except MfnavError as error:
    print(error.status, error.detail)     # 404 Unknown scheme_code
```

The rate limit is per IP and published on [api-docs](https://mfnav.in/api-docs). This
client does not retry, by design — handle `MfnavError` with `status == 429` yourself.

## Licence

This client is MIT. The data is licensed in two parts by mfnav.in: scheme codes, names,
fund houses, ISINs, category labels, NAVs, dates and daily changes are free for any use
including commercial, with no attribution required; the calculated metrics
(`daily_metrics` and `category_metrics`, returned only by `client.fund()`) are mfnav.in's
own work and are **reserved** — quote them with attribution, but ask before redistributing
them in bulk or building them into a commercial product. See
[mfnav.in/terms](https://mfnav.in/terms).

Data is provided as is for informational purposes only and is not investment advice.
Verify figures with AMFI or the relevant AMC before acting on them.
