"""YTD/MTD/WTD period returns — informational only (see jtrade/returns.py)."""

from __future__ import annotations

import pandas as pd
import pytest

from jtrade.returns import period_returns


def test_empty_series_returns_none():
    out = period_returns(pd.Series(dtype=float))
    assert out == {"ytd": None, "mtd": None, "wtd": None}


def test_no_prior_bar_before_any_boundary_returns_none():
    # First bar in the whole series is the first trading day of the year (also the
    # first of its month and week) -- no bar exists before any boundary.
    close = pd.Series([100.0], index=pd.to_datetime(["2024-01-02"]))
    out = period_returns(close)
    assert out == {"ytd": None, "mtd": None, "wtd": None}


def test_ytd_mtd_wtd_known_values():
    dates = pd.to_datetime([
        "2023-11-30",  # unrelated earlier bar
        "2023-12-29",  # last close of prior year      -> YTD base
        "2024-01-02",
        "2024-01-31",  # last close of prior month      -> MTD base
        "2024-02-01",
        "2024-02-02",  # last close of prior week (Fri) -> WTD base
        "2024-02-05",  # Monday of the "as of" week
        "2024-02-06",  # as-of date (Tuesday)
    ])
    closes = [90.0, 100.0, 101.0, 110.0, 111.0, 112.0, 113.0, 120.0]
    close = pd.Series(closes, index=dates)

    out = period_returns(close)
    assert out["ytd"] == pytest.approx((120.0 - 100.0) / 100.0 * 100.0)
    assert out["mtd"] == pytest.approx((120.0 - 110.0) / 110.0 * 100.0)
    assert out["wtd"] == pytest.approx((120.0 - 112.0) / 112.0 * 100.0)


def test_partial_history_only_wtd_and_mtd_available():
    # History starts mid-month, so there's a bar before the week/month started but
    # none before the year started -- YTD is None, MTD/WTD are not.
    dates = pd.to_datetime(["2024-01-15", "2024-01-31", "2024-02-02", "2024-02-06"])
    close = pd.Series([100.0, 110.0, 112.0, 120.0], index=dates)
    out = period_returns(close)
    assert out["ytd"] is None
    assert out["mtd"] == pytest.approx((120.0 - 110.0) / 110.0 * 100.0)
    assert out["wtd"] == pytest.approx((120.0 - 112.0) / 112.0 * 100.0)
