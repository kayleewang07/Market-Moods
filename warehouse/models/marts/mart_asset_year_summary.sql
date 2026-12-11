-- One row per asset and calendar year: return, volatility and worst drawdown.
select
    symbol,
    asset_class,
    extract(year from trade_date)              as calendar_year,
    count(*)                                   as trading_days,
    exp(sum(log_return)) - 1                   as annual_return,
    stddev_samp(log_return) * sqrt(252)        as annualized_volatility,
    min(drawdown)                              as worst_drawdown_from_peak
from {{ ref('fct_daily_returns') }}
group by symbol, asset_class, extract(year from trade_date)
