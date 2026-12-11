"""Deterministic synthetic OHLCV data for offline demos and CI."""

from __future__ import annotations

import zlib

import numpy as np
import pandas as pd


def make_synthetic_market(
    symbol: str, start: str = "2005-01-03", end: str = "2012-12-31", seed: int | None = None
) -> pd.DataFrame:
    """Return a valid OHLCV frame with calm years (1% daily vol) and turbulent ones (3%).

    The seed defaults to a hash of the symbol, so each ticker gets its own but
    reproducible path.
    """
    index = pd.bdate_range(start, end, name="Date")
    if len(index) == 0:
        raise ValueError(f"No business days between {start} and {end}.")
    rng = np.random.default_rng(zlib.crc32(symbol.upper().encode()) if seed is None else seed)
    vol = np.where(index.year.isin((2008, 2011, 2020)), 0.03, 0.01)
    close = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, vol))), index=index)
    return pd.DataFrame(
        {
            "Open": close * 0.999,
            "High": close * 1.01,
            "Low": close * 0.99,
            "Close": close,
            "Volume": rng.integers(1_000_000, 2_000_000, len(index)).astype(float),
        }
    )
