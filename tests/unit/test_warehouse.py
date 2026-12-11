"""Tests for the warehouse extract-and-load step (DuckDB target, no network)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from amrrp.data.cleaning import clean_market_frame
from amrrp.data.synthetic import make_synthetic_market
from amrrp.data.validation import validate_market_frame
from amrrp.warehouse.loader import (
    RAW_COLUMNS,
    DuckDBTarget,
    combine_rows,
    make_target,
    to_raw_rows,
)

duckdb = pytest.importorskip("duckdb")


def _frames(*symbols: str) -> dict[str, pd.DataFrame]:
    return {
        s: clean_market_frame(make_synthetic_market(s, "2020-01-01", "2020-12-31")) for s in symbols
    }


def test_synthetic_market_passes_the_data_contract() -> None:
    for frame in _frames("SPY", "TLT").values():
        validate_market_frame(frame)


def test_synthetic_market_is_reproducible_per_symbol() -> None:
    a1, a2, b = (
        make_synthetic_market(s, "2020-01-01", "2020-03-31") for s in ("SPY", "spy", "TLT")
    )
    pd.testing.assert_frame_equal(a1, a2)
    assert not a1["Close"].equals(b["Close"])


def test_raw_rows_keep_prices_and_add_lineage() -> None:
    frame = _frames("spy")["spy"]
    stamp = datetime(2026, 1, 1, 12, 0)
    rows = to_raw_rows("spy", frame, "synthetic", stamp)
    assert list(rows.columns) == RAW_COLUMNS
    assert len(rows) == len(frame)
    assert set(rows["symbol"]) == {"SPY"}
    assert (rows["close"].to_numpy() == frame["Close"].to_numpy()).all()
    assert (rows["source"] == "synthetic").all()
    assert (rows["loaded_at"] == pd.Timestamp(stamp)).all()


def test_combine_rows_rejects_an_empty_batch() -> None:
    with pytest.raises(ValueError, match="Nothing to load"):
        combine_rows({}, "synthetic")


def test_duckdb_load_is_idempotent_and_only_replaces_loaded_symbols(tmp_path: Path) -> None:
    target = DuckDBTarget(tmp_path / "wh.duckdb")
    frames = _frames("SPY", "TLT")
    first = target.replace_symbols(combine_rows(frames, "synthetic"))
    again = target.replace_symbols(combine_rows({"SPY": frames["SPY"]}, "synthetic"))

    with duckdb.connect(str(tmp_path / "wh.duckdb")) as con:
        counts = dict(
            con.execute("select symbol, count(*) from raw.daily_prices group by symbol").fetchall()
        )
        dupes = con.execute(
            "select count(*) from (select symbol, trade_date from raw.daily_prices "
            "group by 1, 2 having count(*) > 1)"
        ).fetchone()
    assert first == len(frames["SPY"]) + len(frames["TLT"])
    assert again == len(frames["SPY"])
    assert counts == {"SPY": len(frames["SPY"]), "TLT": len(frames["TLT"])}
    assert dupes == (0,)


def test_unknown_target_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unknown target"):
        make_target("bigquery", tmp_path / "x.duckdb")
