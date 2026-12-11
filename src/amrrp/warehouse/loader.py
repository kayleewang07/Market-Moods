"""Load validated daily prices into the warehouse's ``raw.daily_prices`` table.

The loader does no business logic: it writes the cleaned, validated frames exactly as
the research pipeline sees them, plus lineage columns (``source`` and ``loaded_at``).
dbt then builds typed staging views, returns and volatility marts, and runs data tests.

Loads are idempotent: each run deletes the rows for the symbols it is loading and
inserts them again, so re-running a load never duplicates data.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import pandas as pd

RAW_SCHEMA = "raw"
RAW_TABLE = "daily_prices"
RAW_COLUMNS = [
    "symbol",
    "trade_date",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "source",
    "loaded_at",
]
_DDL_COLUMNS = (
    "symbol VARCHAR, trade_date DATE, open DOUBLE, high DOUBLE, low DOUBLE, close DOUBLE, "
    "volume DOUBLE, source VARCHAR, loaded_at TIMESTAMP"
)


def to_raw_rows(
    symbol: str, frame: pd.DataFrame, source: str, loaded_at: datetime | None = None
) -> pd.DataFrame:
    """Convert one validated OHLCV frame into rows of the raw table."""
    stamp = (loaded_at or datetime.now(UTC)).replace(tzinfo=None)
    rows = pd.DataFrame(
        {
            "symbol": symbol.upper(),
            "trade_date": pd.DatetimeIndex(frame.index).date,
            "open": frame["Open"].to_numpy(dtype=float),
            "high": frame["High"].to_numpy(dtype=float),
            "low": frame["Low"].to_numpy(dtype=float),
            "close": frame["Close"].to_numpy(dtype=float),
            "volume": frame["Volume"].to_numpy(dtype=float),
            "source": source,
            "loaded_at": stamp,
        }
    )
    return rows[RAW_COLUMNS]


def combine_rows(
    frames: Mapping[str, pd.DataFrame], source: str, loaded_at: datetime | None = None
) -> pd.DataFrame:
    """Stack several symbols' frames into one raw-table batch with one load timestamp."""
    stamp = loaded_at or datetime.now(UTC)
    parts = [to_raw_rows(symbol, frame, source, stamp) for symbol, frame in frames.items()]
    if not parts:
        raise ValueError("Nothing to load: no symbols were given.")
    return pd.concat(parts, ignore_index=True)


class WarehouseTarget(Protocol):
    """A warehouse that can replace the raw rows for a set of symbols."""

    name: str

    def replace_symbols(self, rows: pd.DataFrame) -> int:
        """Delete existing rows for the batch's symbols, insert the batch, return row count."""
        ...


def _symbol_list(rows: pd.DataFrame) -> list[str]:
    return sorted({str(symbol) for symbol in rows["symbol"]})


class DuckDBTarget:
    """Local DuckDB file: free, no account needed, and what CI uses."""

    name = "duckdb"

    def __init__(self, path: Path) -> None:
        """Use (or create) the DuckDB database file at ``path``."""
        self.path = path

    def replace_symbols(self, rows: pd.DataFrame) -> int:
        """Replace this batch's symbols in ``raw.daily_prices`` inside one transaction."""
        import duckdb

        self.path.parent.mkdir(parents=True, exist_ok=True)
        symbols = _symbol_list(rows)
        with duckdb.connect(str(self.path)) as con:
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {RAW_SCHEMA}")
            con.execute(f"CREATE TABLE IF NOT EXISTS {RAW_SCHEMA}.{RAW_TABLE} ({_DDL_COLUMNS})")
            con.execute("BEGIN TRANSACTION")
            con.execute(
                f"DELETE FROM {RAW_SCHEMA}.{RAW_TABLE} WHERE symbol IN "
                f"({', '.join('?' for _ in symbols)})",
                symbols,
            )
            con.register("batch", rows)
            con.execute(
                f"INSERT INTO {RAW_SCHEMA}.{RAW_TABLE} SELECT {', '.join(RAW_COLUMNS)} FROM batch"
            )
            con.execute("COMMIT")
        return len(rows)


def _require_env(names: Iterable[str]) -> dict[str, str]:
    values = {name: os.environ.get(name, "") for name in names}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise RuntimeError(
            f"Set these environment variables first: {', '.join(missing)} "
            "(see warehouse/README.md)."
        )
    return values


class SnowflakeTarget:
    """Snowflake (the 30-day free trial works). Credentials come from environment variables."""

    name = "snowflake"

    def replace_symbols(self, rows: pd.DataFrame) -> int:
        """Replace this batch's symbols in ``RAW.DAILY_PRICES`` with ``write_pandas``."""
        import snowflake.connector
        from snowflake.connector.pandas_tools import write_pandas

        env = _require_env(
            [
                "SNOWFLAKE_ACCOUNT",
                "SNOWFLAKE_USER",
                "SNOWFLAKE_PASSWORD",
                "SNOWFLAKE_WAREHOUSE",
                "SNOWFLAKE_DATABASE",
            ]
        )
        symbols = _symbol_list(rows)
        upper = rows.rename(columns=str.upper)
        with snowflake.connector.connect(
            account=env["SNOWFLAKE_ACCOUNT"],
            user=env["SNOWFLAKE_USER"],
            password=env["SNOWFLAKE_PASSWORD"],
            warehouse=env["SNOWFLAKE_WAREHOUSE"],
            database=env["SNOWFLAKE_DATABASE"],
            role=os.environ.get("SNOWFLAKE_ROLE") or None,
        ) as con:
            cur = con.cursor()
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {RAW_SCHEMA.upper()}")
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS {RAW_SCHEMA.upper()}.{RAW_TABLE.upper()} "
                f"({_DDL_COLUMNS.replace('DOUBLE', 'FLOAT')})"
            )
            cur.execute("BEGIN")
            cur.execute(
                f"DELETE FROM {RAW_SCHEMA.upper()}.{RAW_TABLE.upper()} WHERE SYMBOL IN "
                f"({', '.join('%s' for _ in symbols)})",
                symbols,
            )
            write_pandas(
                con,
                upper,
                table_name=RAW_TABLE.upper(),
                schema=RAW_SCHEMA.upper(),
                use_logical_type=True,
            )
            cur.execute("COMMIT")
        return len(rows)


class DatabricksTarget:
    """Databricks SQL warehouse (Free Edition works). Credentials come from environment variables."""

    name = "databricks"
    batch_size = 1_000

    def replace_symbols(self, rows: pd.DataFrame) -> int:
        """Replace this batch's symbols in ``<catalog>.raw.daily_prices`` (a Delta table)."""
        from databricks import sql

        env = _require_env(
            ["DATABRICKS_HOST", "DATABRICKS_HTTP_PATH", "DATABRICKS_TOKEN", "DATABRICKS_CATALOG"]
        )
        table = f"{env['DATABRICKS_CATALOG']}.{RAW_SCHEMA}.{RAW_TABLE}"
        symbols = _symbol_list(rows)
        placeholders = ", ".join(f":p{i}" for i in range(len(RAW_COLUMNS)))
        records = [
            {f"p{i}": value for i, value in enumerate(record)}
            for record in rows[RAW_COLUMNS].itertuples(index=False, name=None)
        ]
        with (
            sql.connect(
                server_hostname=env["DATABRICKS_HOST"],
                http_path=env["DATABRICKS_HTTP_PATH"],
                access_token=env["DATABRICKS_TOKEN"],
            ) as con,
            con.cursor() as cur,
        ):
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {env['DATABRICKS_CATALOG']}.{RAW_SCHEMA}")
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS {table} "
                f"({_DDL_COLUMNS.replace('VARCHAR', 'STRING')}) USING DELTA"
            )
            cur.execute(
                f"DELETE FROM {table} WHERE symbol IN "
                f"({', '.join(f':s{i}' for i in range(len(symbols)))})",
                {f"s{i}": symbol for i, symbol in enumerate(symbols)},
            )
            for start in range(0, len(records), self.batch_size):
                cur.executemany(
                    f"INSERT INTO {table} ({', '.join(RAW_COLUMNS)}) VALUES ({placeholders})",
                    records[start : start + self.batch_size],
                )
        return len(rows)


def make_target(name: str, duckdb_path: Path) -> WarehouseTarget:
    """Build the warehouse target named on the command line."""
    targets: dict[str, WarehouseTarget] = {
        "duckdb": DuckDBTarget(duckdb_path),
        "snowflake": SnowflakeTarget(),
        "databricks": DatabricksTarget(),
    }
    if name not in targets:
        raise ValueError(f"Unknown target {name!r}; choose one of {sorted(targets)}.")
    return targets[name]
