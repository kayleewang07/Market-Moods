# Warehouse: ELT with dbt

`amrrp load` extracts validated prices and loads them into `raw.daily_prices`. This dbt
project turns them into analysis-ready tables and tests them. Run every command below
from the **repository root**.

## Models

| Layer | Model | What it holds |
|---|---|---|
| source | `raw.daily_prices` | Rows exactly as loaded, plus `source` and `loaded_at` lineage |
| staging (view) | `stg_daily_prices` | Typed, renamed prices; one row per symbol and day |
| intermediate (view) | `int_daily_returns` | Simple and log returns, days since the previous row |
| marts (table) | `fct_daily_returns` | Returns, drawdown from running peak, 21-day annualized volatility |
| marts (table) | `mart_asset_year_summary` | Yearly return, volatility and worst drawdown per asset |
| marts (table) | `dim_assets` | Asset names and classes (from `seeds/assets.csv`) |

## Tests

`dbt build` runs models and tests in order, and a failing test stops everything downstream.

| Check | Where |
|---|---|
| `(symbol, trade_date)` is unique | staging, intermediate, marts |
| Prices are positive and not null | staging |
| High is the day's highest price, Low the lowest | `tests/assert_high_low_bracket_open_close.sql` |
| No gap over 10 calendar days between rows | `int_daily_returns.days_since_prev` |
| Daily log return within ±50%, drawdown in [−1, 0], volatility in [0, 300%] | intermediate, marts |
| Compounded returns rebuild each asset's last close (no dropped or doubled days) | `tests/assert_returns_reconcile_with_prices.sql` |
| Return logic uses the previous close of the same symbol only | dbt unit test in `models/intermediate/_unit_tests.yml` |
| Every loaded symbol is a known asset (warning only) | staging relationship test |

The project uses no dbt packages, so it builds offline.

## DuckDB (local, free, no account)

```bash
pip install -e ".[warehouse]"
amrrp load                     # add --synthetic to skip the download
dbt build --project-dir warehouse --profiles-dir warehouse
```

The database is `data/warehouse.duckdb`. Query it with `duckdb data/warehouse.duckdb`:

```sql
select symbol, calendar_year, round(annual_return, 3) as ret, round(annualized_volatility, 3) as vol
from marts.mart_asset_year_summary
where calendar_year = 2020
order by vol desc;
```

## Snowflake (free 30-day trial)

1. Sign up at <https://signup.snowflake.com/>, then in a worksheet run
   `create database amrrp;` (the trial's `COMPUTE_WH` warehouse is fine).
2. Install and set credentials:

   ```bash
   pip install -e ".[snowflake]"
   export SNOWFLAKE_ACCOUNT=<org-account>      # e.g. abcdefg-xy12345
   export SNOWFLAKE_USER=<user>
   export SNOWFLAKE_PASSWORD=<password>
   export SNOWFLAKE_WAREHOUSE=COMPUTE_WH
   export SNOWFLAKE_DATABASE=AMRRP
   ```

3. Load and build:

   ```bash
   amrrp load --target snowflake
   dbt build --project-dir warehouse --profiles-dir warehouse --target snowflake
   ```

## Databricks (Free Edition)

1. Sign up at <https://www.databricks.com/learn/free-edition>. Open **SQL Warehouses**,
   pick the starter warehouse and copy the **Server hostname** and **HTTP path** from
   *Connection details*. Create a personal access token under *Settings → Developer*.
2. Install and set credentials:

   ```bash
   pip install -e ".[databricks]"
   export DATABRICKS_HOST=<server-hostname>
   export DATABRICKS_HTTP_PATH=<http-path>
   export DATABRICKS_TOKEN=<token>
   export DATABRICKS_CATALOG=workspace          # the Free Edition default catalog
   ```

3. Load and build:

   ```bash
   amrrp load --target databricks
   dbt build --project-dir warehouse --profiles-dir warehouse --target databricks
   ```

Tables land in readable schemas (`raw`, `staging`, `intermediate`, `marts`, `reference`)
on every target. Credentials are only read from environment variables; never commit them.
