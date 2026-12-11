-- Compounding the daily returns from each symbol's first close must give its last close.
-- Catches dropped or duplicated days between staging and the returns mart.
with bounds as (
    select
        symbol,
        min(trade_date) as first_date,
        max(trade_date) as last_date
    from {{ ref('stg_daily_prices') }}
    group by symbol
),

endpoints as (
    select
        b.symbol,
        f.close_price as first_close,
        l.close_price as last_close
    from bounds as b
    inner join {{ ref('stg_daily_prices') }} as f on f.symbol = b.symbol and f.trade_date = b.first_date
    inner join {{ ref('stg_daily_prices') }} as l on l.symbol = b.symbol and l.trade_date = b.last_date
),

compounded as (
    select symbol, exp(sum(log_return)) as growth
    from {{ ref('fct_daily_returns') }}
    group by symbol
)

select e.symbol, e.first_close * c.growth as rebuilt_last_close, e.last_close
from endpoints as e
inner join compounded as c on c.symbol = e.symbol
where abs(e.first_close * c.growth / e.last_close - 1) > 1e-6
