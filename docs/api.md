# mfnav.in endpoint reference

Base URL `https://mfnav.in`. Every endpoint is a `GET`, returns JSON, and needs no API
key, no registration and no paid tier. The machine-readable spec is
[openapi.json](https://mfnav.in/openapi.json); the full prose reference is
[mfnav.in/api-docs](https://mfnav.in/api-docs).

A scheme is identified by its **AMFI scheme code** (an integer, e.g. `122639`) or its
**ISIN** (a string, e.g. `INF879O01027`). Both work on `/api/funds/{id}` and
`/api/nav/{id}`.

Paginated endpoints take `page` (default 1) and `page_size` (default 250) and return
`total` alongside the rows, so the row key plus `total` is all a walk needs.

## Schemes

| Endpoint | Client method | Returns |
| --- | --- | --- |
| `/api/funds/search?q=&category=` | `search(q, category)` | `results[]` of scheme code, name, fund house, plan and option type, ISIN, category, sub-category. `q` needs 2+ characters. |
| `/api/funds/{scheme_code\|isin}` | `fund(id)` | One scheme: metadata, latest NAV and day change, earliest NAV date, launch and NFO dates, fund structure, average AUM, plus `daily_metrics` and `category_metrics`. |
| `/api/funds/{plan}` and `/api/funds/{plan}/{option}` | `funds_by_plan(plan, option)` | Schemes filtered by plan type (`direct`, `regular`) and optionally option type. |

## NAV history

| Endpoint | Client method | Returns |
| --- | --- | --- |
| `/api/nav/{scheme_code\|isin}?start_date=&end_date=` | `nav_history(id, start_date, end_date)` | `fund_details` plus `data[]` of `nav_date`, `nav`, `day_change_pct`, newest first. Dates are ISO `YYYY-MM-DD`. |

## Date mode

Every scheme's NAV on one day, in one request. No other free Indian NAV API offers this.

| Endpoint | Client method | Returns |
| --- | --- | --- |
| `/api/date/latest` | `latest_date()` | `{"latest_nav_date": "YYYY-MM-DD"}` |
| `/api/date` | `navs_on()` | `data[]` for the latest available date |
| `/api/date/{nav_date}` | `navs_on(nav_date)` | `data[]` of scheme code, name, fund house, ISIN, category, sub-category, `nav`, `day_change_pct` for that date |

## Categories

| Endpoint | Client method | Returns |
| --- | --- | --- |
| `/api/categories/` | `categories()` | Every SEBI sub-category with `id`, `slug` and scheme counts |
| `/api/categories/count/` | — | The number of categories |
| `/api/categories/{id_or_slug}/funds?active_only=` | `category_funds(id_or_slug, active_only)` | Schemes in that category |

## Computed metrics

`fund(id)` returns `daily_metrics` for the scheme's latest NAV date and `category_metrics`
for its SEBI sub-category and plan type (with `n_funds` behind each average). Values are
decimal fractions: `0.1234` means 12.34%. Over the windows 1y, 3y, 5y, 7y and 10y:

- Returns: `cagr_*`, `abs_return_*`, and `cagr_inception` / `abs_return_inception`
- Volatility: `vol_*`, `downside_dev_*`
- Drawdown: `max_dd_*`, `dd_duration_*`
- Risk-adjusted: `sharpe_*`, `sortino_*`, `calmar_*`
- Tail risk: `var_95_*`, `cvar_95_*`, `skewness_*`, `kurtosis_*`

A key is **omitted, never null**, when it cannot be computed — so an overnight or liquid
fund often carries `sharpe_*` with no `sortino_*` or `calmar_*`, because the denominator
is exactly zero. Methodology: [mfnav.in/about](https://mfnav.in/about).

These metrics are reserved, unlike the NAV data: [mfnav.in/terms](https://mfnav.in/terms).

## Errors

Non-2xx responses carry `{"detail": "..."}` and raise `MfnavError` with `.status` and
`.detail`. `404` means the scheme code, ISIN or date is unknown; `429` means the per-IP
rate limit was hit. This client does not retry.
