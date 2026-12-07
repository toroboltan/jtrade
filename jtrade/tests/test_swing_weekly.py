"""Weekly price vs EMA10/SMA30 regime — informational only (see jtrade/swing_weekly.py)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from jtrade.swing_weekly import weekly_ma_regime


def test_empty_series_returns_none():
    out = weekly_ma_regime(pd.Series(dtype=float))
    assert out == {"signal": None, "regime": None, "bars_since": None,
                    "ema_fast": None, "sma_slow": None}


def test_short_history_returns_none():
    # ~20 weeks of daily bars -- fewer than the 30-week SMA needs.
    idx = pd.date_range("2024-01-01", periods=20 * 5, freq="B")
    close = pd.Series(np.full(len(idx), 100.0), index=idx)
    out = weekly_ma_regime(close)
    assert out == {"signal": None, "regime": None, "bars_since": None,
                    "ema_fast": None, "sma_slow": None}


def test_clean_entry_into_bullish_fires_once_then_settles():
    # Flat for 35 weeks (both MAs converge to the flat price, no clear bias),
    # then a sharp sustained rise -- price should cleanly enter "bullish" (above
    # both MAs) exactly once and stay there.
    idx = pd.date_range("2023-01-02", periods=70 * 5, freq="B")  # 70 weeks of daily bars
    flat_days = 35 * 5
    rise_days = len(idx) - flat_days
    flat = np.full(flat_days, 100.0)
    rise = np.linspace(100.0, 260.0, rise_days)
    close = pd.Series(np.concatenate([flat, rise]), index=idx)

    weekly_len = len(close.resample("W-FRI").last().dropna())
    results = []
    # Re-run growing the *weekly-equivalent* window by slicing daily bars in
    # whole-week chunks so each step corresponds to exactly one more weekly bar.
    daily_per_step = 5
    for n_weeks in range(1, weekly_len + 1):
        sub = close.iloc[: n_weeks * daily_per_step]
        results.append(weekly_ma_regime(sub))

    buy_fires = [i for i, r in enumerate(results) if r["signal"] == "Buy"]
    sell_fires = [i for i, r in enumerate(results) if r["signal"] == "Sell"]
    assert len(buy_fires) == 1, f"expected exactly one Buy entry, got {buy_fires}"
    assert sell_fires == []

    cross_i = buy_fires[0]
    assert results[cross_i]["regime"] == "bullish"
    assert results[cross_i]["bars_since"] == 0

    for offset, i in enumerate(range(cross_i + 1, len(results)), start=1):
        assert results[i]["signal"] is None
        assert results[i]["regime"] == "bullish"
        assert results[i]["bars_since"] == offset


def test_neutral_when_price_between_the_two_mas():
    # A mild, choppy uptrend keeps price threaded between a fast-reacting EMA10
    # and a slower SMA30 for a while rather than clearing both at once.
    idx = pd.date_range("2023-01-02", periods=60 * 5, freq="B")
    trend = np.linspace(100.0, 115.0, len(idx))
    wiggle = 3.0 * np.sin(np.linspace(0, 20 * np.pi, len(idx)))
    close = pd.Series(trend + wiggle, index=idx)

    out = weekly_ma_regime(close)
    assert out["regime"] in ("bullish", "bearish", "neutral")
    # At minimum, confirm the function can and does produce the "neutral"
    # classification somewhere across this series' growing history.
    weekly_len = len(close.resample("W-FRI").last().dropna())
    regimes = {
        weekly_ma_regime(close.iloc[: n * 5])["regime"]
        for n in range(30, weekly_len + 1)
    }
    assert "neutral" in regimes
