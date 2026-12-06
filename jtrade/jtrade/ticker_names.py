"""Ticker -> full company/fund name mapping, for dashboard tooltips.

The watchlist workbook and IBKR contract resolution carry no name data (see
`docs/` / commit history), so names are sourced from yfinance (already an optional
project dependency, used as the bars-fetch fallback in `jtrade/data/bars.py`) via
an explicit, on-demand refresh rather than a live lookup on every scan.

Usage: `jtrade refresh-names [--force]` (see jtrade/cli.py).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from .config import Settings
from .universe import load_universe


def load_names(settings: Settings) -> dict[str, str]:
    """Read the static ticker -> name mapping. Missing file is fine (empty dict) —
    callers should render without a tooltip in that case."""
    path = settings.ticker_names_file
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh) or {}


def _save_names(path: Path, names: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(names, fh, indent=2, sort_keys=True)
        fh.write("\n")


def refresh_names(settings: Settings, tickers: list[str] | None = None,
                   force: bool = False, pace_seconds: float = 0.3) -> dict:
    """Fetch full names from yfinance for `tickers` (default: the whole watchlist
    universe), merging into the existing mapping file. By default only tickers not
    already in the file are fetched; pass force=True to refetch everything.

    Returns {"updated": [...], "unchanged": N, "failed": [...]}.
    """
    import yfinance as yf  # optional dependency — imported lazily like data/bars.py does

    if tickers is None:
        tickers = sorted(load_universe(settings).symbols.keys())

    names = load_names(settings)
    to_fetch = tickers if force else [t for t in tickers if t.upper() not in names]

    updated: list[str] = []
    failed: list[str] = []
    for i, ticker in enumerate(to_fetch):
        try:
            info = yf.Ticker(ticker).info
            name = info.get("longName") or info.get("shortName")
            if not name:
                failed.append(ticker)
                continue
            names[ticker.upper()] = name
            updated.append(ticker)
        except Exception:
            failed.append(ticker)
        if i < len(to_fetch) - 1:
            time.sleep(pace_seconds)

    _save_names(settings.ticker_names_file, names)
    return {
        "updated": updated,
        "unchanged": len(tickers) - len(to_fetch),
        "failed": failed,
        "file": str(settings.ticker_names_file),
    }
