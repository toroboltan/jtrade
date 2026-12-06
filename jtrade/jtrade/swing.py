"""EMA5/EMA15 swing-crossover state — informational only.

Mirrors ``indicators.ma_pct_diffs``: computed once per unique symbol alongside
(not through) the criteria engine, and does not feed Stage/Signal or order
proposals. A dedicated column in the dashboard surfaces it for a manual
swing-trading overlay on top of Stage Analysis's own longer-horizon Buy/Sell.
"""

from __future__ import annotations

import pandas as pd


def ema_crossover(close: pd.Series, fast: int = 5, slow: int = 15) -> dict:
    """EMA(fast) vs EMA(slow) swing state.

    Returns:
      signal:     "Buy" only on the bar the fast EMA first closes above the slow
                  EMA, "Sell" only on the bar it first closes below, else None.
      regime:     "bullish" (fast > slow right now) or "bearish", else None.
      bars_since: sessions since the most recent crossover (0 on the cross bar
                  itself), or None if no crossover occurred within the
                  available history.
      ema_fast / ema_slow: latest EMA values, or None if not enough history.
    """
    empty = {"signal": None, "regime": None, "bars_since": None,
              "ema_fast": None, "ema_slow": None}
    if close is None or len(close) < slow + 1:
        return empty

    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    bullish = ema_fast > ema_slow
    # shift(1) introduces a leading NaN, which upcasts the bool Series to dtype
    # object; ~ on that is bitwise int-invert (~False == -1, ~True == -2, both
    # truthy), not logical negation — cast back to bool before inverting.
    prev_bullish = bullish.shift(1).fillna(False).astype(bool)
    cross_up = bullish & ~prev_bullish
    cross_down = (~bullish) & prev_bullish
    crossed = cross_up | cross_down

    signal = None
    if bool(cross_up.iloc[-1]):
        signal = "Buy"
    elif bool(cross_down.iloc[-1]):
        signal = "Sell"

    bars_since = None
    cross_idx = crossed[crossed].index
    if len(cross_idx):
        last_cross_pos = close.index.get_loc(cross_idx[-1])
        bars_since = (len(close) - 1) - last_cross_pos

    return {
        "signal": signal,
        "regime": "bullish" if bool(bullish.iloc[-1]) else "bearish",
        "bars_since": bars_since,
        "ema_fast": float(ema_fast.iloc[-1]),
        "ema_slow": float(ema_slow.iloc[-1]),
    }
