"""YTD/MTD/WTD period returns — informational only.

Mirrors ``indicators.ma_pct_diffs`` and ``swing.ema_crossover``: computed once per
unique symbol alongside (not through) the criteria engine, and does not feed
Stage/Signal or order proposals.
"""

from __future__ import annotations

import pandas as pd


def _pct_since(close: pd.Series, period_start: pd.Timestamp) -> float | None:
    """% change from the last close strictly before `period_start` to the latest
    close — the standard "return since the last close of the prior period"
    convention. None if there's no bar before that date (e.g. insufficient
    history for a recently-listed ticker)."""
    prior = close[close.index < period_start]
    if prior.empty:
        return None
    base = prior.iloc[-1]
    if base == 0:
        return None
    last = close.iloc[-1]
    return float((last - base) / base * 100.0)


def period_returns(close: pd.Series) -> dict:
    """YTD/MTD/WTD % return as of the latest bar in `close`.

    Each is the % change from the last close before the current calendar
    year/month/ISO week started to the latest close. None when `close` is empty
    or has no bar before that boundary.
    """
    empty = {"ytd": None, "mtd": None, "wtd": None}
    if close is None or close.empty:
        return empty

    last_date = close.index[-1]
    year_start = pd.Timestamp(year=last_date.year, month=1, day=1)
    month_start = pd.Timestamp(year=last_date.year, month=last_date.month, day=1)
    week_start = last_date.normalize() - pd.Timedelta(days=last_date.weekday())

    return {
        "ytd": _pct_since(close, year_start),
        "mtd": _pct_since(close, month_start),
        "wtd": _pct_since(close, week_start),
    }
