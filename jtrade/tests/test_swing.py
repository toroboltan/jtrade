"""EMA5/EMA15 swing-crossover state — informational only (see jtrade/swing.py)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from jtrade.swing import ema_crossover
from tests.conftest import make_bars


def test_short_history_returns_none():
    df = make_bars("SHORT", start=100, end=100, n=10, seed=1, noise=0.0)
    out = ema_crossover(df["Close"])
    assert out == {"signal": None, "regime": None, "bars_since": None,
                    "ema_fast": None, "ema_slow": None}


def test_empty_series_returns_none():
    out = ema_crossover(pd.Series(dtype=float))
    assert out == {"signal": None, "regime": None, "bars_since": None,
                    "ema_fast": None, "ema_slow": None}


def test_flat_series_no_crossover():
    df = make_bars("FLAT", start=100, end=100, n=60, seed=2, noise=0.0)
    out = ema_crossover(df["Close"])
    assert out["signal"] is None
    assert out["bars_since"] is None
    assert out["regime"] in ("bullish", "bearish")  # exact == case always bearish, but don't over-assert


def test_clean_crossover_fires_exactly_once_then_settles_into_regime():
    # Flat for 25 bars (both EMAs converge, no cross), then a sharp sustained rise —
    # the fast EMA reacts first and crosses above the slow EMA exactly once.
    flat = np.full(25, 100.0)
    rise = np.linspace(100.0, 220.0, 25)
    close = pd.Series(
        np.concatenate([flat, rise]),
        index=pd.date_range("2024-01-01", periods=50, freq="B"),
    )

    results = [ema_crossover(close.iloc[: i + 1]) for i in range(len(close))]
    buy_fires = [i for i, r in enumerate(results) if r["signal"] == "Buy"]
    sell_fires = [i for i, r in enumerate(results) if r["signal"] == "Sell"]

    assert len(buy_fires) == 1, f"expected exactly one Buy cross, got {buy_fires}"
    assert sell_fires == []

    cross_i = buy_fires[0]
    assert results[cross_i]["regime"] == "bullish"
    assert results[cross_i]["bars_since"] == 0

    # Regime stays bullish afterwards, with bars_since incrementing and no further signal.
    for offset, i in enumerate(range(cross_i + 1, len(close)), start=1):
        assert results[i]["signal"] is None
        assert results[i]["regime"] == "bullish"
        assert results[i]["bars_since"] == offset

    # Before the cross, once both EMAs have enough history, regime is bearish/flat —
    # never bullish — and no signal fires.
    for i in range(15, cross_i):
        assert results[i]["signal"] is None
        assert results[i]["regime"] == "bearish"


def test_sell_cross_after_sustained_decline():
    rise = np.linspace(100.0, 220.0, 25)
    decline = np.linspace(220.0, 100.0, 25)
    close = pd.Series(
        np.concatenate([rise, decline]),
        index=pd.date_range("2024-01-01", periods=50, freq="B"),
    )

    results = [ema_crossover(close.iloc[: i + 1]) for i in range(len(close))]
    sell_fires = [i for i, r in enumerate(results) if r["signal"] == "Sell"]

    assert len(sell_fires) == 1, f"expected exactly one Sell cross, got {sell_fires}"
    cross_i = sell_fires[0]
    assert results[cross_i]["regime"] == "bearish"
    assert results[cross_i]["bars_since"] == 0
    assert results[-1]["regime"] == "bearish"
    assert results[-1]["bars_since"] == len(close) - 1 - cross_i
