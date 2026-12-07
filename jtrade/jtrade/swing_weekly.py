"""Weekly price vs EMA10/SMA30 regime — informational only.

Mirrors ``swing.ema_crossover``'s display convention (fresh signal only on
entry, regime in between) but the underlying condition is different: it's
price-vs-two-moving-averages, not moving-average-vs-moving-average, and it has
a third "neutral" state (price sits between the two MAs). Computed once per
unique symbol alongside (not through) the criteria engine, and does not feed
Stage/Signal or order proposals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def weekly_ma_regime(daily_close: pd.Series, fast: int = 10, slow: int = 30) -> dict:
    """Weekly close vs EMA(fast)/SMA(slow).

    `daily_close` is resampled into weekly bars (W-FRI, last close in each
    week); the most recent bar includes today's close even if the week isn't
    over yet, so the reading is live rather than lagging to the last fully
    closed Friday.

    Returns:
      signal:     "Buy" only the week price first closes above BOTH moving
                  averages, "Sell" only the week it first closes below BOTH,
                  else None.
      regime:     "bullish" (above both), "bearish" (below both), "neutral"
                  (above one, below the other), or None if there isn't enough
                  weekly history.
      bars_since: weeks since the most recent Buy/Sell entry (0 on the entry
                  week itself), or None if currently neutral or no entry
                  occurred within the available history.
      ema_fast / sma_slow: latest weekly MA values, or None if not enough
                  history.
    """
    empty = {"signal": None, "regime": None, "bars_since": None,
             "ema_fast": None, "sma_slow": None}
    if daily_close is None or daily_close.empty:
        return empty

    weekly = daily_close.resample("W-FRI").last().dropna()
    if len(weekly) < slow:
        return empty

    ema_fast = weekly.ewm(span=fast, adjust=False).mean()
    sma_slow = weekly.rolling(slow).mean()
    above_fast = weekly > ema_fast
    above_slow = weekly > sma_slow
    bullish = above_fast & above_slow
    bearish = (~above_fast) & (~above_slow)

    state = pd.Series(
        np.where(bullish, "bullish", np.where(bearish, "bearish", "neutral")),
        index=weekly.index,
    )
    prev_state = state.shift(1).fillna("")
    entered = state != prev_state

    cur = state.iloc[-1]
    signal = None
    if cur == "bullish" and bool(entered.iloc[-1]):
        signal = "Buy"
    elif cur == "bearish" and bool(entered.iloc[-1]):
        signal = "Sell"

    bars_since = None
    if cur in ("bullish", "bearish"):
        same_state = state == cur
        entries = same_state & entered
        entry_idx = entries[entries].index
        if len(entry_idx):
            last_entry_pos = weekly.index.get_loc(entry_idx[-1])
            bars_since = (len(weekly) - 1) - last_entry_pos

    return {
        "signal": signal,
        "regime": cur,
        "bars_since": bars_since,
        "ema_fast": float(ema_fast.iloc[-1]),
        "sma_slow": float(sma_slow.iloc[-1]),
    }
